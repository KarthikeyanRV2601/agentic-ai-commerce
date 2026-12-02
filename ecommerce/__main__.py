"""Run with: python3 -m ecommerce --db data/store.sqlite3"""

import argparse
import logging
import os

from .db import Database
from .http import StoreServer
from .service import Store
from .groq_planner import DEFAULT_MODEL, GroqPlanner


def main():
    parser = argparse.ArgumentParser(description="Shopping chat and transactional ecommerce demo")
    parser.add_argument("--db", default="data/store.sqlite3")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--milestone", type=int, default=5, help="Successful orders per coupon milestone")
    parser.add_argument("--discount-percent", type=int, default=10)
    parser.add_argument("--chat-engine", choices=("offline", "groq"), default="offline")
    parser.add_argument("--groq-model", default=os.environ.get("GROQ_MODEL", DEFAULT_MODEL))
    parser.add_argument("--llm-timeout", type=float, default=15, help="Groq request timeout, 1–30 seconds")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        planner = GroqPlanner(os.environ.get("GROQ_API_KEY"), args.groq_model, args.llm_timeout) if args.chat_engine == "groq" else None
        database = Database(args.db, args.milestone, args.discount_percent)
    except ValueError as error:
        parser.error(str(error))
    with StoreServer((args.host, args.port), Store(database), planner=planner) as server:
        logging.info("Listening on http://%s:%s; database=%s", args.host, server.server_port, database.path)
        logging.info("Chat engine: %s", server.chat.planner.mode)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
