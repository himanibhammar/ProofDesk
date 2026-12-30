"""Accounts and sign-in tokens, in SQLite. Passwords and tokens are stored only as hashes."""

import hashlib
import hmac
import secrets
import sqlite3
import time
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from app import config

# scrypt cost: 16 MB of memory, five times over (one of OWASP's recommended settings).
SCRYPT = {"n": 2**14, "r": 8, "p": 5}

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
    salt BLOB NOT NULL,
    password_hash BLOB NOT NULL
);
CREATE TABLE IF NOT EXISTS tokens (
    token_hash TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users (id),
    expires_at REAL NOT NULL
);
"""


@contextmanager
def connect() -> Iterator[sqlite3.Connection]:
    """One connection for one operation: commits on success, then closes."""
    # SQLite creates the file but not its folder.
    Path(config.USERS_DB).parent.mkdir(parents=True, exist_ok=True)
    database = sqlite3.connect(config.USERS_DB)
    try:
        database.executescript(SCHEMA)
        with database:  # commits, or rolls back on an error
            yield database
    finally:
        database.close()


def _hash_password(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode(), salt=salt, **SCRYPT)


def token_digest(token: str) -> str:
    """Tokens are long and random, so a fast hash is enough to store them."""
    return hashlib.sha256(token.encode()).hexdigest()


def _new_token(database: sqlite3.Connection, user_id: str) -> str:
    token = secrets.token_urlsafe(32)
    now = time.time()
    database.execute("DELETE FROM tokens WHERE expires_at <= ?", (now,))
    database.execute(
        "INSERT INTO tokens VALUES (?, ?, ?)",
        (token_digest(token), user_id, now + config.TOKEN_HOURS * 3600),
    )
    return token


def register(username: str, password: str) -> str | None:
    """Create an account and sign it in. Returns a token, or None if the name is taken."""
    user_id = uuid.uuid4().hex
    salt = secrets.token_bytes(16)
    password_hash = _hash_password(password, salt)
    with connect() as database:
        try:
            database.execute(
                "INSERT INTO users VALUES (?, ?, ?, ?)", (user_id, username, salt, password_hash)
            )
        except sqlite3.IntegrityError:
            return None
        return _new_token(database, user_id)


def login(username: str, password: str) -> tuple[str, str] | None:
    """Returns (token, username as registered), or None if either one is wrong."""
    with connect() as database:
        row = database.execute(
            "SELECT id, username, salt, password_hash FROM users WHERE username = ?", (username,)
        ).fetchone()
    if row is None:
        # Hash anyway, so an unknown name takes as long to refuse as a wrong password.
        _hash_password(password, b"no such user....")
        return None
    user_id, stored_name, salt, password_hash = row
    if not hmac.compare_digest(_hash_password(password, salt), password_hash):
        return None
    with connect() as database:
        return _new_token(database, user_id), stored_name


def user_for_token(token: str) -> str | None:
    """The ID of the user this token belongs to, if it is known and has not expired."""
    with connect() as database:
        row = database.execute(
            "SELECT user_id FROM tokens WHERE token_hash = ? AND expires_at > ?",
            (token_digest(token), time.time()),
        ).fetchone()
    return row[0] if row else None


def logout(token: str) -> None:
    with connect() as database:
        database.execute("DELETE FROM tokens WHERE token_hash = ?", (token_digest(token),))


def user_id_for(username: str) -> str | None:
    with connect() as database:
        row = database.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
    return row[0] if row else None
