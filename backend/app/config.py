"""Settings read from environment variables. No API keys belong here."""

import os

# The only browser origin allowed to call this API.
FRONTEND_ORIGIN: str = os.getenv("FRONTEND_ORIGIN", "http://localhost:3000")

# Upload limits.
MAX_FILE_MB: int = int(os.getenv("MAX_FILE_MB", "10"))
MAX_FILES: int = int(os.getenv("MAX_FILES", "10"))

# Chunk sizes, in characters.
CHUNK_SIZE: int = int(os.getenv("CHUNK_SIZE", "1000"))
CHUNK_OVERLAP: int = int(os.getenv("CHUNK_OVERLAP", "150"))
