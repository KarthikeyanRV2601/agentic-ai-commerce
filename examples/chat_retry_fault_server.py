"""Local-only learning fixture: hide one committed add reply behind an injected 503."""

import argparse
from pathlib import Path
import tempfile
import threading

from ecommerce.chat import ChatService
from ecommerce.db import Database
from ecommerce.http import StoreServer
from ecommerce.service import APIError, Store


class LostReplyChat(ChatService):
    def __init__(self, database):
        super().__init__(database)
        self.armed = True
        self.fault_lock = threading.Lock()

    def send(self, *args, **kwargs):
        result, replay = super().send(*args, **kwargs)
        if not replay and not result["error"] and any(step["tool"] == "add_to_cart" for step in result["trace"]):
            with self.fault_lock:
                if self.armed:
                    self.armed = False
                    raise APIError(503, "DEMO_CHAT_REPLY_UNAVAILABLE",
                                   "Demo: your cart update committed, but its reply was hidden. Retry the same message safely.")
        return result, replay


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8768)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="daily-supply-chat-retry-") as directory:
        database = Database(Path(directory) / "demo.sqlite3", 1, 10)
        with StoreServer(("127.0.0.1", args.port), Store(database)) as server:
            server.chat = LostReplyChat(database)
            print(f"Injected chat retry demo: http://127.0.0.1:{server.server_port}/chat", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass


if __name__ == "__main__":
    main()
