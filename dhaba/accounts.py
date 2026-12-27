"""Register and log in. Passwords are stored only as Argon2 hashes."""
import logging
import sqlite3
from datetime import datetime, timedelta

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from dhaba.database import connect
from dhaba.errors import DhabaError, LoginFailed, UsernameTaken
from dhaba.models import User

logger = logging.getLogger(__name__)
hasher = PasswordHasher()


def current_time() -> datetime:
    return datetime.now()


def _register(username: str, password: str, role: str) -> User:
    if len(password) < 8:
        raise DhabaError("Password must be at least 8 characters")

    password_hash = hasher.hash(password)
    try:
        with connect() as db:
            cursor = db.execute(
                "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                (username, password_hash, role),
            )
            user_id = cursor.lastrowid
    except sqlite3.IntegrityError as error:
        raise UsernameTaken(username) from error

    return User(user_id, username, role)


def register(username: str, password: str) -> User:
    return _register(username, password, "customer")


def register_staff(username: str, password: str) -> User:
    return _register(username, password, "staff")


def is_locked(username: str) -> bool:
    with connect() as db:
        row = db.execute(
            "SELECT locked_until FROM users WHERE username = ?", (username,)
        ).fetchone()

    if row is None or row["locked_until"] is None:
        return False

    locked_until = datetime.fromisoformat(row["locked_until"])
    return current_time() < locked_until


def login(username: str, password: str) -> User:
    with connect() as db:
        row = db.execute(
            "SELECT * FROM users WHERE username = ?",
            (username,),
        ).fetchone()

    if row is None:
        raise LoginFailed()

    if row["locked_until"]:
        locked_until = datetime.fromisoformat(row["locked_until"])
        if current_time() < locked_until:
            raise LoginFailed()

    try:
        hasher.verify(row["password_hash"], password)
    except VerifyMismatchError:
        attempts = row["failed_password_attempts"] + 1
        locked_until = None
        if attempts >= 5:
            locked_until = (current_time() + timedelta(minutes=1)).isoformat()

        with connect() as db:
            db.execute(
                "UPDATE users SET failed_password_attempts = ?, locked_until = ? "
                "WHERE id = ?",
                (attempts, locked_until, row["id"]),
            )
        raise LoginFailed()

    with connect() as db:
        db.execute(
            "UPDATE users SET failed_password_attempts = 0, locked_until = NULL "
            "WHERE id = ?",
            (row["id"],),
        )

    return User(row["id"], row["username"], row["role"])
