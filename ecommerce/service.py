"""Domain operations. Every public method reads a snapshot or commits one transaction."""

from datetime import datetime, timezone
import hashlib
import json
import re
import secrets
import uuid


def now():
    return datetime.now(timezone.utc).isoformat()


class APIError(Exception):
    def __init__(self, status, code, message, details=None):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.details = details or {}


def quantity_value(value):
    if type(value) is not int or not 1 <= value <= 1000000:
        raise APIError(400, "INVALID_QUANTITY", "quantity must be an integer from 1 to 1000000")
    return value


def identifier(value, field):
    if not isinstance(value, str) or not value or len(value) > 128:
        raise APIError(400, "INVALID_REQUEST", f"{field} must be a nonempty string of at most 128 characters")
    return value


class Store:
    def __init__(self, database):
        self.db = database

    def list_products(self):
        with self.db.transaction() as connection:
            return {"currency": "USD", "products": [dict(row) for row in connection.execute(
                "SELECT * FROM products ORDER BY id"
            )]}

    @staticmethod
    def _cart(connection, cart_id, *, require_open=False):
        cart = connection.execute("SELECT * FROM carts WHERE id = ?", (cart_id,)).fetchone()
        if cart is None:
            raise APIError(404, "CART_NOT_FOUND", "Cart does not exist")
        if require_open and cart["status"] != "open":
            raise APIError(409, "CART_ALREADY_CHECKED_OUT", "Cart has already been checked out")
        return cart

    @staticmethod
    def _cart_view(connection, cart_id):
        cart = dict(Store._cart(connection, cart_id))
        order = connection.execute("SELECT id FROM orders WHERE cart_id = ?", (cart_id,)).fetchone()
        items = [dict(row) for row in connection.execute(
            "SELECT p.id AS product_id, p.name, p.unit_price_cents, p.inventory AS available_inventory, "
            "ci.quantity, p.unit_price_cents * ci.quantity AS line_total_cents "
            "FROM cart_items ci JOIN products p ON p.id = ci.product_id "
            "WHERE ci.cart_id = ? ORDER BY p.id", (cart_id,)
        )]
        return {**cart, "currency": "USD", "items": items,
                "gross_cents": sum(item["line_total_cents"] for item in items),
                "order_id": order["id"] if order else None,
                "pricing": "current_catalog_prices"}

    def create_cart(self):
        cart_id = str(uuid.uuid4())
        with self.db.transaction(write=True) as connection:
            connection.execute("INSERT INTO carts (id, created_at) VALUES (?, ?)", (cart_id, now()))
            return self._cart_view(connection, cart_id)

    def get_cart(self, cart_id):
        with self.db.transaction() as connection:
            return self._cart_view(connection, cart_id)

    def set_item(self, cart_id, product_id, quantity, *, add=False):
        identifier(product_id, "product_id")
        quantity_value(quantity)
        with self.db.transaction(write=True) as connection:
            self._cart(connection, cart_id, require_open=True)
            product = connection.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
            if product is None:
                raise APIError(404, "PRODUCT_NOT_FOUND", "Product does not exist")
            existing = connection.execute(
                "SELECT quantity FROM cart_items WHERE cart_id = ? AND product_id = ?",
                (cart_id, product_id),
            ).fetchone()
            if not add and existing is None:
                raise APIError(404, "ITEM_NOT_FOUND", "Product is not in this cart")
            target = quantity + (existing["quantity"] if add and existing else 0)
            quantity_value(target)
            if target > product["inventory"]:
                raise APIError(409, "INSUFFICIENT_STOCK", "Requested quantity exceeds current inventory",
                               {"product_id": product_id, "available": product["inventory"]})
            connection.execute(
                "INSERT INTO cart_items VALUES (?, ?, ?) ON CONFLICT(cart_id, product_id) "
                "DO UPDATE SET quantity = excluded.quantity", (cart_id, product_id, target)
            )
            return self._cart_view(connection, cart_id)

    def remove_item(self, cart_id, product_id):
        with self.db.transaction(write=True) as connection:
            self._cart(connection, cart_id, require_open=True)
            result = connection.execute("DELETE FROM cart_items WHERE cart_id = ? AND product_id = ?",
                                        (cart_id, product_id))
            if not result.rowcount:
                raise APIError(404, "ITEM_NOT_FOUND", "Product is not in this cart")
            return self._cart_view(connection, cart_id)

    @staticmethod
    def _order_view(connection, order_id):
        order = connection.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
        if order is None:
            raise APIError(404, "ORDER_NOT_FOUND", "Order does not exist")
        return {**dict(order), "items": [dict(row) for row in connection.execute(
            "SELECT product_id, product_name, unit_price_cents, quantity, line_total_cents "
            "FROM order_items WHERE order_id = ? ORDER BY product_id", (order_id,)
        )]}

    def get_order(self, order_id):
        with self.db.transaction() as connection:
            return self._order_view(connection, order_id)

    def checkout(self, cart_id, idempotency_key, coupon_code=None):
        if not isinstance(idempotency_key, str) or not re.fullmatch(r"[A-Za-z0-9._:-]{1,128}", idempotency_key):
            raise APIError(400, "INVALID_IDEMPOTENCY_KEY",
                           "Idempotency-Key is required: 1-128 ASCII letters, digits, '.', '_', ':', or '-'")
        if coupon_code is not None:
            identifier(coupon_code, "coupon_code")
        fingerprint = hashlib.sha256(json.dumps(
            {"cart_id": cart_id, "coupon_code": coupon_code}, sort_keys=True
        ).encode()).hexdigest()
        with self.db.transaction(write=True) as connection:
            previous = connection.execute(
                "SELECT * FROM checkout_requests WHERE idempotency_key = ?", (idempotency_key,)
            ).fetchone()
            if previous:
                if previous["request_fingerprint"] != fingerprint:
                    raise APIError(409, "IDEMPOTENCY_CONFLICT", "Key was already used with a different checkout")
                return self._order_view(connection, previous["order_id"]), True
            self._cart(connection, cart_id, require_open=True)
            items = connection.execute(
                "SELECT p.*, ci.quantity FROM cart_items ci JOIN products p ON p.id = ci.product_id "
                "WHERE ci.cart_id = ? ORDER BY p.id", (cart_id,)
            ).fetchall()
            if not items:
                raise APIError(409, "EMPTY_CART", "Cannot check out an empty cart")
            for item in items:
                if item["quantity"] > item["inventory"]:
                    raise APIError(409, "INSUFFICIENT_STOCK", "Inventory changed; adjust the cart and retry",
                                   {"product_id": item["id"], "available": item["inventory"]})
            percent = 0
            if coupon_code is not None:
                coupon = connection.execute("SELECT * FROM coupons WHERE code = ?", (coupon_code,)).fetchone()
                if coupon is None:
                    raise APIError(404, "COUPON_NOT_FOUND", "Coupon does not exist")
                if connection.execute("SELECT 1 FROM orders WHERE coupon_code = ?", (coupon_code,)).fetchone():
                    raise APIError(409, "COUPON_ALREADY_REDEEMED", "Coupon has already been redeemed")
                percent = coupon["discount_percent"]
            gross = sum(item["unit_price_cents"] * item["quantity"] for item in items)
            discount = (gross * percent + 50) // 100  # Round half up once on the order total.
            order_id = str(uuid.uuid4())
            connection.execute(
                "INSERT INTO orders VALUES (?, ?, 'USD', ?, ?, ?, ?, ?, ?)",
                (order_id, cart_id, gross, discount, gross - discount, coupon_code, percent, now()),
            )
            for item in items:
                # Defensive conditional update; writer serialization also protects the preceding reads.
                updated = connection.execute(
                    "UPDATE products SET inventory = inventory - ? WHERE id = ? AND inventory >= ?",
                    (item["quantity"], item["id"], item["quantity"]),
                )
                if updated.rowcount != 1:
                    raise APIError(409, "INSUFFICIENT_STOCK", "Inventory changed; retry checkout")
                connection.execute("INSERT INTO order_items VALUES (?, ?, ?, ?, ?, ?)",
                                   (order_id, item["id"], item["name"], item["unit_price_cents"],
                                    item["quantity"], item["unit_price_cents"] * item["quantity"]))
            connection.execute("UPDATE carts SET status = 'checked_out' WHERE id = ?", (cart_id,))
            connection.execute("INSERT INTO checkout_requests VALUES (?, ?, ?)",
                               (idempotency_key, fingerprint, order_id))
            return self._order_view(connection, order_id), False

    @staticmethod
    def _coupon_view(connection, code):
        return dict(connection.execute(
            "SELECT c.*, CASE WHEN o.id IS NULL THEN 'available' ELSE 'redeemed' END AS status, "
            "o.id AS redeemed_order_id FROM coupons c LEFT JOIN orders o ON o.coupon_code = c.code "
            "WHERE c.code = ?", (code,)
        ).fetchone())

    def generate_coupon(self):
        with self.db.transaction(write=True) as connection:
            settings = connection.execute("SELECT * FROM settings WHERE id = 1").fetchone()
            count = connection.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
            # Milestones cannot have gaps: only this operation inserts the next milestone.
            generated = connection.execute("SELECT COUNT(*) FROM coupons").fetchone()[0]
            milestone = (generated + 1) * settings["milestone_interval"]
            if count < milestone:
                raise APIError(409, "NO_ELIGIBLE_MILESTONE", "No unrewarded order milestone is eligible",
                               {"successful_orders": count, "next_milestone": milestone})
            code = "SAVE-" + secrets.token_hex(16).upper()
            connection.execute("INSERT INTO coupons VALUES (?, ?, ?, ?)",
                               (code, milestone, settings["discount_percent"], now()))
            return self._coupon_view(connection, code)

    def list_coupons(self):
        with self.db.transaction() as connection:
            return {"coupons": [self._coupon_view(connection, row["code"]) for row in
                                connection.execute("SELECT code FROM coupons ORDER BY milestone").fetchall()]}

    def list_orders(self):
        with self.db.transaction() as connection:
            return {"orders": [self._order_view(connection, row["id"]) for row in
                               connection.execute("SELECT id FROM orders ORDER BY created_at, id").fetchall()]}

    def report(self):
        with self.db.transaction() as connection:
            totals = dict(connection.execute(
                "SELECT COUNT(*) AS successful_orders, COALESCE(SUM(gross_cents), 0) AS gross_revenue_cents, "
                "COALESCE(SUM(discount_cents), 0) AS total_discounts_cents, "
                "COALESCE(SUM(net_cents), 0) AS net_revenue_cents FROM orders"
            ).fetchone())
            generated = connection.execute("SELECT COUNT(*) FROM coupons").fetchone()[0]
            redeemed = connection.execute("SELECT COUNT(*) FROM orders WHERE coupon_code IS NOT NULL").fetchone()[0]
            return {"currency": "USD", **totals, "purchased_quantity_by_product": [dict(row) for row in
                    connection.execute("SELECT product_id, SUM(quantity) AS quantity FROM order_items "
                                       "GROUP BY product_id ORDER BY product_id")],
                    "coupons": {"generated": generated, "available": generated - redeemed, "redeemed": redeemed}}
