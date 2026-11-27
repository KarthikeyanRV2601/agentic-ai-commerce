from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sqlite3
import tempfile
import threading
import unittest

from ecommerce.db import Database
from ecommerce.service import APIError, Store


def compete(functions):
    """Release independent operations together; propagate unexpected worker failures."""
    barrier = threading.Barrier(len(functions))

    def run(function):
        barrier.wait(timeout=10)
        try:
            return function()
        except APIError as error:
            return error

    with ThreadPoolExecutor(max_workers=len(functions)) as executor:
        futures = [executor.submit(run, function) for function in functions]
        return [future.result(timeout=20) for future in futures]


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "store.sqlite3"
        self.db = Database(self.path, milestone_interval=2, discount_percent=10)
        self.store = Store(self.db)

    def cart(self, product="coffee", quantity=1):
        cart = self.store.create_cart()
        self.store.set_item(cart["id"], product, quantity, add=True)
        return cart["id"]

    def purchase(self, product="coffee", quantity=1):
        cart = self.cart(product, quantity)
        return self.store.checkout(cart, cart)[0]

    def eligible_coupon(self):
        self.purchase()
        self.purchase()
        return self.store.generate_coupon()["code"]

    def error(self, code, operation):
        with self.assertRaises(APIError) as caught:
            operation()
        self.assertEqual(caught.exception.code, code)
        return caught.exception

    def inventory(self, product):
        return next(p["inventory"] for p in self.store.list_products()["products"] if p["id"] == product)

    def test_cart_validation_add_update_remove_and_prices(self):
        self.assertGreaterEqual(len(self.store.list_products()["products"]), 5)
        cart = self.cart(quantity=2)
        updated = self.store.set_item(cart, "coffee", 1, add=True)
        self.assertEqual((updated["items"][0]["quantity"], updated["gross_cents"]), (3, 3897))
        updated = self.store.set_item(cart, "coffee", 4)
        self.assertEqual(updated["gross_cents"], 5196)
        for value in (0, -1, True, 1.5, "1", None, 1000001):
            with self.subTest(value=value):
                self.error("INVALID_QUANTITY", lambda: self.store.set_item(cart, "tea", value, add=True))
        self.error("PRODUCT_NOT_FOUND", lambda: self.store.set_item(cart, "unknown", 1, add=True))
        self.error("ITEM_NOT_FOUND", lambda: self.store.set_item(cart, "tea", 1))
        self.error("INSUFFICIENT_STOCK", lambda: self.store.set_item(cart, "kettle", 3, add=True))
        self.assertEqual(self.store.remove_item(cart, "coffee")["items"], [])
        self.error("ITEM_NOT_FOUND", lambda: self.store.remove_item(cart, "coffee"))

    def test_empty_and_missing_resources(self):
        cart = self.store.create_cart()["id"]
        self.error("EMPTY_CART", lambda: self.store.checkout(cart, "empty"))
        self.error("CART_NOT_FOUND", lambda: self.store.get_cart("missing"))
        self.error("ORDER_NOT_FOUND", lambda: self.store.get_order("missing"))
        self.error("COUPON_NOT_FOUND", lambda: self.store.checkout(self.cart(), "bad-coupon", "missing"))

    def test_prices_are_revalidated_and_order_is_immutable_snapshot(self):
        cart = self.cart(quantity=2)
        with self.db.transaction(write=True) as connection:
            connection.execute("UPDATE products SET name = 'Renamed', unit_price_cents = 1001 WHERE id = 'coffee'")
        self.assertEqual(self.store.get_cart(cart)["gross_cents"], 2002)
        order, replay = self.store.checkout(cart, "price-change")
        self.assertFalse(replay)
        self.assertEqual(order["gross_cents"], 2002)
        self.assertEqual(order["items"][0]["product_name"], "Renamed")
        with self.db.transaction(write=True) as connection:
            connection.execute("UPDATE products SET name = 'Changed again', unit_price_cents = 3 WHERE id = 'coffee'")
        self.assertEqual(self.store.get_order(order["id"]), order)
        self.assertEqual(self.store.get_cart(cart)["order_id"], order["id"])

    def test_inventory_changes_do_not_reserve_stock_in_cart(self):
        first, second = self.cart("kettle", 2), self.cart("kettle")
        self.store.checkout(second, "second")
        self.error("INSUFFICIENT_STOCK", lambda: self.store.checkout(first, "first"))
        self.assertEqual(self.inventory("kettle"), 1)
        self.assertEqual(self.store.get_cart(first)["status"], "open")
        self.store.set_item(first, "kettle", 1)
        self.store.checkout(first, "first")  # Failed requests do not reserve their key.
        self.assertEqual(self.inventory("kettle"), 0)

    def test_simultaneous_same_key_creates_exactly_one_order_and_survives_restart(self):
        cart = self.cart(quantity=3)
        results = compete([lambda: self.store.checkout(cart, "one-key") for _ in range(10)])
        self.assertEqual(len({order["id"] for order, _ in results}), 1)
        self.assertEqual(sum(not replay for _, replay in results), 1)
        self.assertEqual(self.inventory("coffee"), 97)
        restarted = Store(Database(self.path, 2, 10))
        self.assertEqual(restarted.checkout(cart, "one-key"), (results[0][0], True))
        self.assertEqual(restarted.report()["successful_orders"], 1)

    def test_simultaneous_different_keys_same_cart_only_one_succeeds(self):
        cart = self.cart()
        results = compete([lambda i=i: self.store.checkout(cart, f"key-{i}") for i in range(8)])
        self.assertEqual(sum(not isinstance(result, APIError) for result in results), 1)
        self.assertTrue(all(result.code == "CART_ALREADY_CHECKED_OUT" for result in results if isinstance(result, APIError)))
        self.error("CART_ALREADY_CHECKED_OUT", lambda: self.store.set_item(cart, "coffee", 2))
        self.error("CART_ALREADY_CHECKED_OUT", lambda: self.store.remove_item(cart, "coffee"))

    def test_independent_instances_compete_for_limited_inventory(self):
        carts = [self.cart("kettle") for _ in range(8)]
        stores = [Store(Database(self.path, 2, 10)) for _ in carts]
        results = compete([lambda c=c, s=s: s.checkout(c, c) for c, s in zip(carts, stores)])
        self.assertEqual(sum(not isinstance(result, APIError) for result in results), 2)
        self.assertEqual(self.inventory("kettle"), 0)
        self.assertTrue(all(result.code == "INSUFFICIENT_STOCK" for result in results if isinstance(result, APIError)))
        self.assertEqual(self.store.report()["successful_orders"], 2)

    def test_idempotency_payload_conflicts_and_key_validation(self):
        cart = self.cart()
        order, _ = self.store.checkout(cart, "used-key")
        self.error("IDEMPOTENCY_CONFLICT", lambda: self.store.checkout(self.cart(), "used-key"))
        self.error("IDEMPOTENCY_CONFLICT", lambda: self.store.checkout(cart, "used-key", "different"))
        for key in (None, "", "spaces forbidden", "a" * 129):
            self.error("INVALID_IDEMPOTENCY_KEY", lambda: self.store.checkout(cart, key))
        self.assertEqual(self.store.get_order(order["id"]), order)

    def test_coupon_milestones_and_concurrent_generation(self):
        self.error("NO_ELIGIBLE_MILESTONE", self.store.generate_coupon)
        self.purchase()
        self.error("NO_ELIGIBLE_MILESTONE", self.store.generate_coupon)
        self.purchase()
        results = compete([self.store.generate_coupon for _ in range(8)])
        generated = [result for result in results if not isinstance(result, APIError)]
        self.assertEqual(len(generated), 1)
        self.assertEqual(generated[0]["milestone"], 2)
        self.assertTrue(all(result.code == "NO_ELIGIBLE_MILESTONE" for result in results if isinstance(result, APIError)))
        for _ in range(4):
            self.purchase()
        self.assertEqual(self.store.generate_coupon()["milestone"], 4)
        self.assertEqual(self.store.generate_coupon()["milestone"], 6)
        self.error("NO_ELIGIBLE_MILESTONE", self.store.generate_coupon)

    def test_competing_coupon_redemption_and_retry(self):
        code = self.eligible_coupon()
        carts = [self.cart() for _ in range(6)]
        results = compete([lambda c=c: self.store.checkout(c, c, code) for c in carts])
        winners = [result for result in results if not isinstance(result, APIError)]
        self.assertEqual(len(winners), 1)
        self.assertTrue(all(result.code == "COUPON_ALREADY_REDEEMED" for result in results if isinstance(result, APIError)))
        order = winners[0][0]
        self.assertEqual(self.store.checkout(order["cart_id"], order["cart_id"], code), (order, True))
        self.assertEqual(self.store.report()["coupons"], {"generated": 1, "available": 0, "redeemed": 1})
        loser = next(cart for cart in carts if cart != order["cart_id"])
        self.assertEqual(self.store.get_cart(loser)["status"], "open")
        self.store.checkout(loser, loser)  # A failed coupon request can retry without a coupon.

    def test_stock_failure_does_not_consume_coupon(self):
        code = self.eligible_coupon()
        cart = self.cart("kettle", 2)
        self.purchase("kettle")
        before = self.store.report()
        self.error("INSUFFICIENT_STOCK", lambda: self.store.checkout(cart, "failure", code))
        self.assertEqual(self.store.report(), before)
        self.assertEqual(self.store.list_coupons()["coupons"][0]["status"], "available")
        self.store.set_item(cart, "kettle", 1)
        self.store.checkout(cart, "failure", code)

    def test_failure_after_partial_writes_rolls_back_every_effect(self):
        code = self.eligible_coupon()
        cart = self.cart()
        self.store.set_item(cart, "tea", 1, add=True)
        before_report = self.store.report()
        before_products = self.store.list_products()
        with self.db.transaction(write=True) as connection:
            connection.execute("CREATE TRIGGER inject_failure BEFORE UPDATE ON products "
                               "WHEN OLD.id = 'tea' BEGIN SELECT RAISE(ABORT, 'injected failure'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            self.store.checkout(cart, "rollback-key", code)
        self.assertEqual(self.store.report(), before_report)
        self.assertEqual(self.store.list_products(), before_products)
        self.assertEqual(self.store.get_cart(cart)["status"], "open")
        self.assertEqual(self.store.list_coupons()["coupons"][0]["status"], "available")
        with self.db.transaction(write=True) as connection:
            self.assertIsNone(connection.execute(
                "SELECT 1 FROM checkout_requests WHERE idempotency_key = 'rollback-key'").fetchone())
            connection.execute("DROP TRIGGER inject_failure")
        self.assertFalse(self.store.checkout(cart, "rollback-key", code)[1])

    def test_rounding_half_up_and_hundred_percent_never_negative(self):
        code = self.eligible_coupon()
        with self.db.transaction(write=True) as connection:
            connection.execute("UPDATE products SET unit_price_cents = 5 WHERE id = 'coffee'")
        order, _ = self.store.checkout(self.cart(), "rounding", code)
        self.assertEqual((order["gross_cents"], order["discount_cents"], order["net_cents"]), (5, 1, 4))
        other = Store(Database(Path(self.directory.name) / "free.sqlite3", 1, 100))
        first = other.create_cart()["id"]
        other.set_item(first, "coffee", 1, add=True)
        other.checkout(first, "first")
        coupon = other.generate_coupon()["code"]
        second = other.create_cart()["id"]
        other.set_item(second, "coffee", 1, add=True)
        free, _ = other.checkout(second, "free", coupon)
        self.assertEqual((free["gross_cents"], free["discount_cents"], free["net_cents"]), (1299, 1299, 0))

    def test_round_once_on_order_not_per_line(self):
        code = self.eligible_coupon()
        with self.db.transaction(write=True) as connection:
            connection.execute("UPDATE products SET unit_price_cents = 5 WHERE id IN ('coffee', 'tea')")
        cart = self.cart()
        self.store.set_item(cart, "tea", 1, add=True)
        order, _ = self.store.checkout(cart, "round-once", code)
        self.assertEqual((order["gross_cents"], order["discount_cents"], order["net_cents"]), (10, 1, 9))

    def test_report_reconciles_and_is_read_only(self):
        self.assertEqual(self.store.report()["net_revenue_cents"], 0)
        code = self.eligible_coupon()
        self.store.checkout(self.cart("tea", 3), "tea-order", code)
        self.purchase("mug", 2)
        self.store.generate_coupon()
        orders = self.store.list_orders()["orders"]
        coupons = self.store.list_coupons()["coupons"]
        report = self.store.report()
        self.assertEqual(report["successful_orders"], len(orders))
        for report_key, order_key in (("gross_revenue_cents", "gross_cents"),
                                      ("total_discounts_cents", "discount_cents"), ("net_revenue_cents", "net_cents")):
            self.assertEqual(report[report_key], sum(order[order_key] for order in orders))
        quantities = {}
        for order in orders:
            for item in order["items"]:
                quantities[item["product_id"]] = quantities.get(item["product_id"], 0) + item["quantity"]
        self.assertEqual({item["product_id"]: item["quantity"] for item in report["purchased_quantity_by_product"]}, quantities)
        self.assertEqual(report["coupons"]["generated"], len(coupons))
        self.assertEqual(report["coupons"]["redeemed"], sum(coupon["status"] == "redeemed" for coupon in coupons))
        with self.db.transaction() as connection:
            before = "\n".join(connection.iterdump())
        for _ in range(3):
            self.assertEqual(self.store.report(), report)
        with self.db.transaction() as connection:
            self.assertEqual("\n".join(connection.iterdump()), before)

    def test_configuration_persists_and_invalid_configuration_is_rejected(self):
        self.purchase()
        self.assertEqual(Store(Database(self.path, 2, 10)).report()["successful_orders"], 1)
        with self.assertRaises(ValueError):
            Database(self.path, 5, 10)
        for interval, percent in ((0, 10), (2, 0), (2, 101), (True, 10), (2, 10.5)):
            with self.assertRaises(ValueError):
                Database(self.path, interval, percent)


if __name__ == "__main__":
    unittest.main()
