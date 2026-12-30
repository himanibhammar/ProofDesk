import socket
from pathlib import Path

import pytest

from app import accounts, config, embeddings
from users import TEST_USERS, token_for

LOCAL = ("127.0.0.1", "::1", "localhost")


@pytest.fixture(scope="session", autouse=True)
def embedding_model() -> None:
    """Load the model before the network is blocked (it downloads on a fresh machine)."""
    embeddings.get_model()


@pytest.fixture(autouse=True)
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Fail any test that tries to connect outside this machine."""
    real_connect = socket.socket.connect

    def connect(self: socket.socket, address: object) -> None:
        if isinstance(address, tuple) and address[0] not in LOCAL:
            raise AssertionError("Tests must not use the network.")
        real_connect(self, address)

    monkeypatch.setattr(socket.socket, "connect", connect)


@pytest.fixture(autouse=True)
def temporary_database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Give every test its own empty databases, so tests never touch real data."""
    monkeypatch.setattr(config, "CHROMA_DIR", str(tmp_path / "chroma"))
    monkeypatch.setattr(config, "USERS_DB", str(tmp_path / "users.db"))
    with accounts.connect() as database:
        for user_id in TEST_USERS:
            database.execute("INSERT INTO users VALUES (?, ?, x'', x'')", (user_id, user_id))
            database.execute(
                "INSERT INTO tokens VALUES (?, ?, 1e12)",
                (accounts.token_digest(token_for(user_id)), user_id),
            )
