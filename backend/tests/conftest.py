from pathlib import Path

import pytest

from app import config


@pytest.fixture(autouse=True)
def temporary_database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Give every test its own empty ChromaDB, so tests never touch real data."""
    monkeypatch.setattr(config, "CHROMA_DIR", str(tmp_path / "chroma"))
