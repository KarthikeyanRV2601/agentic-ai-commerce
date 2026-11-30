"""Connection-per-transaction SQLite storage and repeatable initialization."""

from contextlib import contextmanager
from pathlib import Path
import sqlite3


SEED_PRODUCTS = (
    ("coffee", "Coffee Beans", 1299, 100),
    ("tea", "Green Tea", 849, 100),
    ("mug", "Ceramic Mug", 1500, 50),
    ("filter", "Coffee Filters", 599, 100),
    ("kettle", "Limited Edition Kettle", 4999, 2),
)


class Database:
    def __init__(self, path, milestone_interval=5, discount_percent=10):
        if type(milestone_interval) is not int or not 1 <= milestone_interval <= 1000000:
            raise ValueError("milestone_interval must be an integer between 1 and 1000000")
        if type(discount_percent) is not int or not 1 <= discount_percent <= 100:
            raise ValueError("discount_percent must be an integer between 1 and 100")
        # Each operation opens a connection; plain :memory: databases would not share state.
        if str(path) == ":memory:":
            raise ValueError("Use a file-backed database; connections are transaction-scoped")
        self.path = str(Path(path).resolve())
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        connection = self.connect()
        try:
            # WAL permits reader/writer overlap; SQLite still serializes write transactions.
            connection.execute("PRAGMA journal_mode=WAL")
            # Keep executescript outside the seed transaction: it can commit pending work.
            connection.executescript(Path(__file__).with_name("schema.sql").read_text())
            # Concurrent startups must agree on settings and seed the catalog only once.
            connection.execute("BEGIN IMMEDIATE")
            settings = connection.execute("SELECT * FROM settings WHERE id = 1").fetchone()
            if settings is None:
                connection.execute(
                    "INSERT INTO settings VALUES (1, ?, ?, 'USD')",
                    (milestone_interval, discount_percent),
                )
                connection.executemany("INSERT INTO products VALUES (?, ?, ?, ?)", SEED_PRODUCTS)
            elif (settings["milestone_interval"], settings["discount_percent"]) != (
                milestone_interval, discount_percent
            ):
                # Changing n would reinterpret existing milestones; require the original configuration.
                raise ValueError("Configuration differs from persisted settings; use the original values")
            connection.commit()
        except BaseException:
            connection.rollback()
            raise
        finally:
            connection.close()

    def connect(self):
        # Create connections in the calling thread instead of sharing them across requests.
        # Disable implicit transactions; transaction() controls BEGIN/COMMIT explicitly.
        # A competing writer may wait up to ten seconds before SQLite reports contention.
        connection = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        connection.row_factory = sqlite3.Row
        # Foreign-key enforcement must be enabled separately on every SQLite connection.
        connection.execute("PRAGMA foreign_keys=ON")
        # Prefer durable commit acknowledgements over relaxed synchronization performance.
        connection.execute("PRAGMA synchronous=FULL")
        return connection

    @contextmanager
    def transaction(self, *, write=False):
        connection = self.connect()
        try:
            # Reserve the writer before service code checks stock, coupons, or replay keys.
            # Read operations use one snapshot so multi-query views/reports remain consistent.
            connection.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield connection
            # Exiting the with block commits before a service method's return reaches the HTTP layer.
            connection.commit()
        except BaseException:
            # Interrupts as well as ordinary failures must roll back partially written operations.
            connection.rollback()
            raise
        finally:
            connection.close()
