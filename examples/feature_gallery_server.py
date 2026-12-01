"""Isolated, local-only screenshot fixtures; never imported by normal app startup."""

import argparse
from pathlib import Path
import tempfile
from threading import Lock
from urllib.parse import urlsplit
import uuid

from ecommerce.db import Database
from ecommerce.http import Handler, StoreServer
from ecommerce.service import APIError, Store


class GalleryHandler(Handler):
    def _dispatch(self):
        path = urlsplit(self.path).path
        scenario = self.server.scenario
        if scenario == "recovery" and self.command == "GET" and path == "/products":
            if self.server.take_fault("catalog"):
                raise APIError(503, "DEMO_STORE_UNAVAILABLE", "Screenshot fixture: the store is temporarily unavailable. Reconnect to continue.")

        if self.command == "POST" and path.startswith("/payments/") and path.endswith("/confirm"):
            if scenario in {"price-change", "stock-change", "coupon-race"} and self.server.take_fault("payment-boundary"):
                payment = self.server.chat.get_payment(path.split("/")[2])
                product = payment["quote"]["items"][0]["product_id"]
                if scenario == "coupon-race":
                    code = payment["quote"]["coupon_code"]
                    if code is None:
                        raise APIError(400, "DEMO_COUPON_REQUIRED", "This fixture needs an available coupon applied before payment")
                    # A competing real checkout consumes the same coupon before this confirmation.
                    other = self.server.store.create_cart()
                    self.server.store.set_item(other["id"], product, 1, add=True)
                    self.server.store.checkout(other["id"], str(uuid.uuid4()), code)
                else:
                    with self.server.store.db.transaction(write=True) as connection:
                        if scenario == "price-change":
                            connection.execute("UPDATE products SET unit_price_cents = unit_price_cents + 100 WHERE id = ?", (product,))
                        else:
                            connection.execute("UPDATE products SET inventory = 0 WHERE id = ?", (product,))

        response = super()._dispatch()
        if scenario == "recovery" and self.command == "POST":
            if path.endswith("/messages") and response[0] == 200:
                result = response[1]
                added = any(step["tool"] == "add_to_cart" for step in result["trace"])
                if not result["error"] and added and self.server.take_fault("chat-reply"):
                    raise APIError(503, "DEMO_CHAT_REPLY_UNAVAILABLE", "Screenshot fixture: the bag update committed, but its reply was hidden. Retry the same message safely.")
            if path.endswith("/confirm") and response[0] == 201 and self.server.take_fault("payment-reply"):
                raise APIError(503, "DEMO_PAYMENT_REPLY_UNAVAILABLE", "Screenshot fixture: payment committed, but its reply was hidden. Select Pay demo again to recover the original order.")
        return response


class GalleryServer(StoreServer):
    def __init__(self, address, store, scenario):
        self.scenario = scenario
        self.fault_lock = Lock()
        self.used_faults = set()
        super().__init__(address, store)
        self.RequestHandlerClass = GalleryHandler

    def take_fault(self, name):
        with self.fault_lock:
            if name in self.used_faults:
                return False
            self.used_faults.add(name)
            return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8770)
    parser.add_argument("--scenario", choices=("normal", "recovery", "price-change", "stock-change", "coupon-race"), default="normal")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="daily-supply-gallery-") as directory:
        store = Store(Database(Path(directory) / "gallery.sqlite3", 1, 10))
        if args.scenario == "coupon-race":
            cart = store.create_cart()
            store.set_item(cart["id"], "tea", 1, add=True)
            store.checkout(cart["id"], str(uuid.uuid4()))
            store.generate_coupon()
        with GalleryServer(("127.0.0.1", args.port), store, args.scenario) as server:
            print(f"Gallery fixture: http://127.0.0.1:{server.server_port}/ — {args.scenario}; temporary n=1/x=10 data", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass


if __name__ == "__main__":
    main()
