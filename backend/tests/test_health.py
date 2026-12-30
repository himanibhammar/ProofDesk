import pytest
from fastapi.testclient import TestClient

from app.config import FRONTEND_ORIGINS, parse_origins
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
    response = preflight(FRONTEND_ORIGINS[0])
    assert response.headers["access-control-allow-origin"] == FRONTEND_ORIGINS[0]


def test_cors_rejects_other_origins() -> None:
    response = preflight("http://example.com")
    assert "access-control-allow-origin" not in response.headers


def test_origins_are_read_as_exact_addresses() -> None:
    value = "https://ProofDesk.vercel.app/, http://localhost:3000"
    assert parse_origins(value) == ["https://proofdesk.vercel.app", "http://localhost:3000"]


@pytest.mark.parametrize(
    "value",
    ["*", "https://*.vercel.app", "proofdesk.vercel.app", "https://a.example/app", "https://a.example,"],
)
def test_bad_origins_stop_the_server(value: str) -> None:
    with pytest.raises(ValueError):
        parse_origins(value)
