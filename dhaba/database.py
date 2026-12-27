"""Open the database safely and create the tables."""
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager

from dhaba import config

TABLES = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'customer',
    failed_password_attempts INTEGER NOT NULL DEFAULT 0,
    locked_until TEXT
);
CREATE TABLE IF NOT EXISTS menu (
    name TEXT PRIMARY KEY,
    price INTEGER NOT NULL,
    cook_seconds REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    dish TEXT NOT NULL REFERENCES menu(name),
    quantity INTEGER NOT NULL,
    total INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'placed'
);
CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    dish TEXT NOT NULL REFERENCES menu(name),
    quantity INTEGER NOT NULL,
    total INTEGER NOT NULL
);
"""

MENU = [
    ("chai", 80, 0.5),
    ("naan", 40, 0.5),
    ("karahi", 1200, 2),
    ("biryani", 350, 1.5),
]


@contextmanager
def connect() -> Iterator[sqlite3.Connection]:
    """Save on success, undo on error, and always close."""
    db = sqlite3.connect(config.DB_PATH)
    db.row_factory = sqlite3.Row
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def create_tables() -> None:
    with connect() as db:
        db.executescript(TABLES)
        db.executemany("INSERT OR IGNORE INTO menu VALUES (?, ?, ?)", MENU)


def get_db():
    """FastAPI-compatible database dependency with yield and safe closing."""
    with connect() as db:
        yield db
