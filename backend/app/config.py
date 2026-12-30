"""Settings read from environment variables. No API keys belong here."""

import os
from pathlib import Path
from urllib.parse import urlsplit

BACKEND_DIR = Path(__file__).resolve().parent.parent



def parse_origins(value: str) -> list[str]:
    """Comma-separated web addresses, as the exact origins a browser sends.

    Stops the server on a wildcard or a path, which would not do what was meant.
    """
    origins = []
    for item in value.split(","):
        origin = item.strip().rstrip("/").lower()
        parts = urlsplit(origin)
        if (
            parts.scheme not in ("http", "https")
            or not parts.netloc
            or "*" in origin
            or origin != f"{parts.scheme}://{parts.netloc}"
        ):
            raise ValueError(f"Not a web origin like https://example.com: {item.strip()!r}")
        origins.append(origin)
    return origins


# The only browser origins allowed to call this API.
# FRONTEND_ORIGIN is the older name, still used by compose.yaml.
FRONTEND_ORIGINS: list[str] = parse_origins(
    os.getenv("FRONTEND_URL") or os.getenv("FRONTEND_ORIGIN") or "http://localhost:3000"
)

# Upload limits.
MAX_FILE_MB: int = int(os.getenv("MAX_FILE_MB", "10"))
MAX_FILES: int = int(os.getenv("MAX_FILES", "10"))

# Chunk sizes, in characters.
CHUNK_SIZE: int = int(os.getenv("CHUNK_SIZE", "1000"))
CHUNK_OVERLAP: int = int(os.getenv("CHUNK_OVERLAP", "150"))

# Everything users create lives under DATA_DIR: point it at a persistent disk when deploying.
DATA_DIR = Path(os.getenv("DATA_DIR", str(BACKEND_DIR)))
CHROMA_DIR: str = os.getenv("CHROMA_DIR", str(DATA_DIR / "chroma_data"))

# Where the downloaded embedding model is kept.
MODEL_CACHE_DIR: str = os.getenv("MODEL_CACHE_DIR", str(BACKEND_DIR / "model_cache"))

# Accounts: the SQLite file, and how long a sign-in lasts.
USERS_DB: str = os.getenv("USERS_DB", str(DATA_DIR / "users.db"))
TOKEN_HOURS: int = int(os.getenv("TOKEN_HOURS", "168"))  # one week

# Small English model that runs on the CPU. Changing it needs an empty CHROMA_DIR.
EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5")

# Chunks embedded at once. A larger batch needs much more memory.
EMBED_BATCH_SIZE: int = int(os.getenv("EMBED_BATCH_SIZE", "8"))

# How many chunks a search returns.
SEARCH_K: int = int(os.getenv("SEARCH_K", "6"))

# AI provider. The key is never configured here: each request brings its own.
GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-6-luna")
ANTHROPIC_MODEL: str = os.getenv("ANTHROPIC_MODEL", "claude-haiku-5-5")
PROVIDER_TIMEOUT_SECONDS: int = int(os.getenv("PROVIDER_TIMEOUT_SECONDS", "60"))
