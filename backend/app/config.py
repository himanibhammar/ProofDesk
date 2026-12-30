"""Settings read from environment variables. No API keys belong here."""

import os
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent

# The only browser origin allowed to call this API. Browsers send it without a final slash.
FRONTEND_ORIGIN: str = os.getenv("FRONTEND_ORIGIN", "http://localhost:3000").rstrip("/")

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

# How many chunks a search returns.
SEARCH_K: int = int(os.getenv("SEARCH_K", "6"))

# AI provider. The key is never configured here: each request brings its own.
GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-6-luna")
ANTHROPIC_MODEL: str = os.getenv("ANTHROPIC_MODEL", "claude-haiku-5-5")
PROVIDER_TIMEOUT_SECONDS: int = int(os.getenv("PROVIDER_TIMEOUT_SECONDS", "60"))
