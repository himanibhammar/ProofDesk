from fastapi.testclient import TestClient

from app.config import FRONTEND_ORIGIN
from app.main import app

client = TestClient(app)


def preflight(origin: str):
    """Send the check a browser makes before a cross-origin request."""
    return client.options(
        "/health",
        headers={"Origin": origin, "Access-Control-Request-Method": "GET"},
    )


def test_health() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_cors_allows_frontend_origin() -> None:
    response = preflight(FRONTEND_ORIGIN)
    assert response.headers["access-control-allow-origin"] == FRONTEND_ORIGIN


def test_cors_rejects_other_origins() -> None:
    response = preflight("http://example.com")
    assert "access-control-allow-origin" not in response.headers
