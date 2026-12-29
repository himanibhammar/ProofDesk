import socket
from pathlib import Path

import pytest

from app import config, embeddings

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
    """Give every test its own empty ChromaDB, so tests never touch real data."""
    monkeypatch.setattr(config, "CHROMA_DIR", str(tmp_path / "chroma"))
