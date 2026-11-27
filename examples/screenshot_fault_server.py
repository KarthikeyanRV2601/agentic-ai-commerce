"""Local-only recovery demo: python3 -m examples.screenshot_fault_server.

Uses a temporary database and injects two one-shot HTTP 503 responses:
one catalog failure, then one lost-successful-checkout-response simulation.
Never imported by the application's normal entry point.
"""

import argparse
from pathlib import Path
import tempfile
from threading import Lock
from urllib.parse import urlsplit

from ecommerce.db import Database
from ecommerce.http import Handler, StoreServer
from ecommerce.service import APIError, Store


class RecoveryDemoHandler(Handler):
    def _dispatch(self):
        path = urlsplit(self.path).path
        with self.server.fault_lock:
            fail_catalog = self.command == "GET" and path == "/products" and self.server.fail_catalog_once
            if fail_catalog:
                self.server.fail_catalog_once = False
        if fail_catalog:
            raise APIError(503, "DEMO_STORE_UNAVAILABLE", "The store is temporarily unavailable. Please try again.")

        response = super()._dispatch()
        # The real checkout transaction has committed before this response is discarded.
        # Its idempotency record must therefore be returned on the next matching request.
        if self.command == "POST" and path.endswith("/checkout") and response[0] == 201:
            with self.server.fault_lock:
                suppress_response = self.server.fail_checkout_response_once
                self.server.fail_checkout_response_once = False
            if suppress_response:
                raise APIError(503, "DEMO_CHECKOUT_RESPONSE_UNAVAILABLE",
                               "We couldn’t confirm the checkout response. Retry checkout to retrieve your order.")
        return response


class RecoveryDemoServer(StoreServer):
    def __init__(self, address, store):
        self.fault_lock = Lock()
        self.fail_catalog_once = True
        self.fail_checkout_response_once = True
        super().__init__(address, store)
        self.RequestHandlerClass = RecoveryDemoHandler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8767)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="daily-supply-recovery-") as directory:
        store = Store(Database(Path(directory) / "demo.sqlite3", 1, 10))
        with RecoveryDemoServer(("127.0.0.1", args.port), store) as server:
            print(f"Recovery demo: http://127.0.0.1:{server.server_port} (temporary data, injected failures)", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass


if __name__ == "__main__":
    main()
