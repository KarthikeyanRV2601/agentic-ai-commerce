"""Run with: python3 -m ecommerce --db data/store.sqlite3"""

import argparse
import logging

from .db import Database
from .http import StoreServer
from .service import Store


def main():
    parser = argparse.ArgumentParser(description="Offline shopping chat and transactional ecommerce demo")
    parser.add_argument("--db", default="data/store.sqlite3")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--milestone", type=int, default=5, help="Successful orders per coupon milestone")
    parser.add_argument("--discount-percent", type=int, default=10)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        database = Database(args.db, args.milestone, args.discount_percent)
    except ValueError as error:
        parser.error(str(error))
    with StoreServer((args.host, args.port), Store(database)) as server:
        logging.info("Listening on http://%s:%s; database=%s", args.host, server.server_port, database.path)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
