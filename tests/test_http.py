from http.client import HTTPConnection
import json
from pathlib import Path
import tempfile
import threading
import unittest

from ecommerce.db import Database
from ecommerce.http import StoreServer
from ecommerce.service import Store
from tests.test_store import compete


class HTTPTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.store = Store(Database(Path(self.directory.name) / "http.sqlite3", 2, 10))
        self.server = StoreServer(("127.0.0.1", 0), self.store)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
        self.directory.cleanup()

    def request(self, method, path, body=None, headers=None, raw=None):
        connection = HTTPConnection("127.0.0.1", self.server.server_port, timeout=20)
        try:
            request_headers = {"Content-Type": "application/json", **(headers or {})}
            connection.request(method, path, body=raw if raw is not None else json.dumps(body or {}),
                               headers=request_headers)
            response = connection.getresponse()
            return response.status, json.loads(response.read()), dict(response.getheaders())
        finally:
            connection.close()

    def cart(self, product="coffee"):
        status, cart, headers = self.request("POST", "/carts")
        self.assertEqual(status, 201)
        self.assertEqual(headers["Location"], f"/carts/{cart['id']}")
        status, _, _ = self.request("POST", f"/carts/{cart['id']}/items", {"product_id": product, "quantity": 1})
        self.assertEqual(status, 200)
        return cart["id"]

    def test_http_cart_lifecycle_and_order_retrieval(self):
        cart = self.cart()
        status, view, _ = self.request("PUT", f"/carts/{cart}/items/coffee", {"quantity": 2})
        self.assertEqual((status, view["gross_cents"]), (200, 2598))
        status, view, _ = self.request("DELETE", f"/carts/{cart}/items/coffee")
        self.assertEqual((status, view["items"]), (200, []))
        self.request("POST", f"/carts/{cart}/items", {"product_id": "tea", "quantity": 1})
        status, order, headers = self.request("POST", f"/carts/{cart}/checkout", headers={"Idempotency-Key": cart})
        self.assertEqual(status, 201)
        self.assertEqual(headers["Idempotency-Replayed"], "false")
        status, retrieved, _ = self.request("GET", headers["Location"])
        self.assertEqual((status, retrieved), (200, order))
        status, view, _ = self.request("GET", f"/carts/{cart}")
        self.assertEqual((status, view["status"]), (200, "checked_out"))

    def test_competing_http_retries_return_same_order(self):
        cart = self.cart()
        results = compete([lambda: self.request("POST", f"/carts/{cart}/checkout",
                                               headers={"Idempotency-Key": cart}) for _ in range(8)])
        self.assertEqual(sum(status == 201 for status, _, _ in results), 1)
        self.assertEqual(sum(status == 200 for status, _, _ in results), 7)
        self.assertEqual(len({body["id"] for _, body, _ in results}), 1)

    def test_competing_http_checkout_cannot_oversell(self):
        carts = [self.cart("kettle") for _ in range(6)]
        results = compete([lambda c=c: self.request("POST", f"/carts/{c}/checkout",
                                                   headers={"Idempotency-Key": c}) for c in carts])
        self.assertEqual(sum(status == 201 for status, _, _ in results), 2)
        failures = [body for status, body, _ in results if status != 201]
        self.assertEqual(len(failures), 4)
        self.assertTrue(all(body["error"]["code"] == "INSUFFICIENT_STOCK" for body in failures))

    def test_invalid_json_fields_media_and_quantity(self):
        cases = (
            ("{", {}, 400, "INVALID_JSON"),
            ('{"quantity":1,"quantity":2}', {}, 400, "INVALID_JSON"),
            ('{"x":NaN}', {}, 400, "INVALID_JSON"),
            ("[]", {}, 400, "INVALID_REQUEST"),
            ('{"unknown":1}', {}, 400, "INVALID_REQUEST"),
            ("{}", {"Content-Type": "text/plain"}, 415, "UNSUPPORTED_MEDIA_TYPE"),
            (" " * 65537, {}, 413, "REQUEST_TOO_LARGE"),
        )
        for raw, headers, expected_status, code in cases:
            with self.subTest(code=code, raw=raw[:20]):
                status, body, _ = self.request("POST", "/carts", raw=raw, headers=headers)
                self.assertEqual((status, body["error"]["code"]), (expected_status, code))
        cart = self.cart()
        status, body, _ = self.request("POST", f"/carts/{cart}/items", {"product_id": "tea", "quantity": True})
        self.assertEqual((status, body["error"]["code"]), (400, "INVALID_QUANTITY"))
        status, body, _ = self.request("POST", f"/carts/{cart}/checkout")
        self.assertEqual((status, body["error"]["code"]), (400, "INVALID_IDEMPOTENCY_KEY"))

    def test_health_routes_methods_and_admin_listing(self):
        self.assertEqual(self.request("GET", "/health")[:2], (200, {"status": "ok"}))
        self.assertEqual(len(self.request("GET", "/products")[1]["products"]), 5)
        self.assertEqual(self.request("GET", "/unknown")[0], 404)
        status, body, headers = self.request("POST", "/products")
        self.assertEqual((status, body["error"]["code"], headers["Allow"]), (405, "METHOD_NOT_ALLOWED", "GET"))
        for path in ("/admin/report", "/admin/orders", "/admin/coupons"):
            self.assertEqual(self.request("GET", path)[0], 200)

    def test_frontend_assets_are_allowlisted_and_api_remains_json(self):
        for path, content_type, marker in (
            ("/", "text/html", b"The Daily Supply"),
            ("/assets/app.js", "text/javascript", b"prepareCheckout"),
            ("/assets/styles.css", "text/css", b".app-shell"),
            ("/assets/checkout-state.mjs", "text/javascript", b"shouldRetainCheckout"),
            ("/assets/warehouse.svg", "image/svg+xml", b"<svg"),
            ("/assets/daily-ritual.jpg", "image/jpeg", b"\xff\xd8\xff"),
            *((f"/assets/products/{product}.jpg", "image/jpeg", b"\xff\xd8\xff")
              for product in ("coffee", "tea", "mug", "filter", "kettle")),
        ):
            with self.subTest(path=path):
                connection = HTTPConnection("127.0.0.1", self.server.server_port, timeout=10)
                try:
                    connection.request("GET", path)
                    response = connection.getresponse()
                    body = response.read()
                    self.assertEqual(response.status, 200)
                    self.assertTrue(response.getheader("Content-Type").startswith(content_type))
                    self.assertIn(marker, body)
                    self.assertEqual(response.getheader("X-Content-Type-Options"), "nosniff")
                    self.assertIn("default-src 'self'", response.getheader("Content-Security-Policy"))
                    connection.request("HEAD", path)
                    head = connection.getresponse()
                    self.assertEqual(head.status, 200)
                    self.assertEqual(int(head.getheader("Content-Length")), len(body))
                    self.assertEqual(head.read(), b"")
                finally:
                    connection.close()
        for path in ("/assets/../db.py", "/assets/%2e%2e/db.py", "/assets/schema.sql", "/index.html"):
            self.assertEqual(self.request("GET", path)[0], 404)
        self.assertEqual(self.request("POST", "/")[0], 405)

    def test_admin_coupon_generation_checkout_and_replay_conflict(self):
        for _ in range(2):
            cart = self.cart()
            self.assertEqual(self.request("POST", f"/carts/{cart}/checkout",
                                          headers={"Idempotency-Key": cart})[0], 201)
        status, coupon, _ = self.request("POST", "/admin/coupons")
        self.assertEqual(status, 201)
        cart = self.cart()
        status, order, _ = self.request("POST", f"/carts/{cart}/checkout", {"coupon_code": coupon["code"]},
                                        headers={"Idempotency-Key": cart})
        self.assertEqual((status, order["discount_cents"]), (201, 130))
        status, replay, _ = self.request("POST", f"/carts/{cart}/checkout", {"coupon_code": coupon["code"]},
                                         headers={"Idempotency-Key": cart})
        self.assertEqual((status, replay), (200, order))
        status, body, _ = self.request("POST", f"/carts/{cart}/checkout", headers={"Idempotency-Key": cart})
        self.assertEqual((status, body["error"]["code"]), (409, "IDEMPOTENCY_CONFLICT"))


if __name__ == "__main__":
    unittest.main()
