"""Settings read from environment variables. No API keys belong here."""

import os

# The only browser origin allowed to call this API.
FRONTEND_ORIGIN: str = os.getenv("FRONTEND_ORIGIN", "http://localhost:3000")
