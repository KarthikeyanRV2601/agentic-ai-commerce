"""Shopper-only tool contracts. Neither the planner nor tool arguments choose a cart ID."""

from contextlib import contextmanager
from dataclasses import dataclass
import json
import uuid

from .service import APIError, Store, identifier, now, quantity_value


@dataclass(frozen=True)
class ToolCall:
    name: str
    arguments: dict


def definition(name, description, properties=None):
    properties = properties or {}
    return {"name": name, "description": description, "inputSchema": {
        "type": "object", "properties": properties, "required": list(properties),
        "additionalProperties": False,
    }}


PRODUCT = {"type": "string", "minLength": 1, "maxLength": 128}
QUANTITY = {"type": "integer", "minimum": 1, "maximum": 1000000}
TOOL_DEFINITIONS = [
    definition("list_products", "List current product IDs, prices, and available stock."),
    definition("view_cart", "Read the current session's cart."),
    definition("add_to_cart", "Add units to the session's cart; does not reserve inventory.",
               {"product_id": PRODUCT, "quantity": QUANTITY}),
    definition("set_cart_quantity", "Replace an existing cart line's quantity.",
               {"product_id": PRODUCT, "quantity": QUANTITY}),
    definition("remove_from_cart", "Remove a product from the cart.", {"product_id": PRODUCT}),
    definition("apply_coupon", "Validate and save a provided coupon; does not redeem it.",
               {"coupon_code": {"type": "string", "minLength": 1, "maxLength": 128}}),
    definition("remove_coupon", "Remove the saved coupon."),
    definition("prepare_checkout", "Create a dummy payment link. Does not place an order or pay."),
]
REGISTRY = {tool["name"]: tool for tool in TOOL_DEFINITIONS}


class TransactionDatabase:
    """Let existing Store operations participate in the caller's atomic offline turn.

    The outer ChatService transaction owns commit/rollback. No network/model calls
    may run inside it; a future LLM adapter needs a separate orchestration boundary.
    """
    def __init__(self, connection):
        self.connection = connection

    @contextmanager
    def transaction(self, *, write=False):
        yield self.connection


class ShoppingTools:
    def __init__(self, connection, session):
        self.connection = connection
        self.session = session
        self.store = Store(TransactionDatabase(connection))

    def execute(self, call):
        # Validate even locally generated calls: the next planner may be an untrusted model.
        tool = REGISTRY.get(call.name)
        if tool is None:
            raise APIError(400, "UNKNOWN_TOOL", "This shopping tool is not allowed")
        schema = tool["inputSchema"]
        if not isinstance(call.arguments, dict) or set(call.arguments) != set(schema["required"]):
            raise APIError(400, "INVALID_TOOL_ARGUMENTS", "Tool arguments do not match its contract")
        for key, value in call.arguments.items():
            if key == "quantity":
                quantity_value(value)
            else:
                identifier(value, key)
        # Only names in REGISTRY can reach a handler; arbitrary method/SQL execution is impossible.
        return getattr(self, call.name)(**call.arguments)

    def list_products(self):
        return self.store.list_products()

    def view_cart(self):
        return self.store.get_cart(self.session["cart_id"])

    def _invalidate_payment(self):
        self.session["payment_id"] = None

    def add_to_cart(self, product_id, quantity):
        if self.view_cart()["status"] == "checked_out":
            self.session["cart_id"] = self.store.create_cart()["id"]
            self.session["coupon_code"] = None
        cart = self.store.set_item(self.session["cart_id"], product_id, quantity, add=True)
        self._invalidate_payment()
        return cart

    def set_cart_quantity(self, product_id, quantity):
        cart = self.store.set_item(self.session["cart_id"], product_id, quantity)
        self._invalidate_payment()
        return cart

    def remove_from_cart(self, product_id):
        cart = self.store.remove_item(self.session["cart_id"], product_id)
        self._invalidate_payment()
        return cart

    def apply_coupon(self, coupon_code):
        quote = self.store.quote_checkout(self.session["cart_id"], coupon_code)
        self.session["coupon_code"] = coupon_code
        self._invalidate_payment()
        return quote

    def remove_coupon(self):
        self.session["coupon_code"] = None
        self._invalidate_payment()
        return {"coupon_code": None}

    def prepare_checkout(self):
        quote = self.store.quote_checkout(self.session["cart_id"], self.session["coupon_code"])
        previous = self.connection.execute("SELECT * FROM dummy_payments WHERE id = ?",
                                           (self.session["payment_id"],)).fetchone()
        if previous and json.loads(previous["quote_json"]) == quote:
            payment_id = previous["id"]
        else:
            payment_id = str(uuid.uuid4())
            self.connection.execute("INSERT INTO dummy_payments VALUES (?, ?, ?, ?, ?, ?)",
                                    (payment_id, self.session["id"], self.session["cart_id"],
                                     self.session["coupon_code"], json.dumps(quote), now()))
        self.session["payment_id"] = payment_id
        return {"payment_id": payment_id, "redirect_url": f"/payment?id={payment_id}", "quote": quote}
