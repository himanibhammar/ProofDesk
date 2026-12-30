import sqlite3

import pytest
from fastapi.testclient import TestClient

from app import accounts, config
from app.main import app, get_provider
from test_documents import make_pdf

client = TestClient(app)
PASSWORD = "correct horse battery"


def register(username: str, password: str = PASSWORD):
    return client.post("/auth/register", json={"username": username, "password": password})


def login(username: str, password: str = PASSWORD):
    return client.post("/auth/login", json={"username": username, "password": password})


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def new_user(username: str) -> dict[str, str]:
    return bearer(register(username).json()["token"])


def protected_calls(headers: dict[str, str]) -> list:
    """One request to each endpoint that needs a user."""
    pdf = ("a.pdf", make_pdf(["Hello"]), "application/pdf")
    return [
        client.post("/documents", files=[("files", pdf)], headers=headers),
        client.get("/documents", headers=headers),
        client.delete("/documents/anything", headers=headers),
        client.post("/ask", json={"question": "Hi?"}, headers={**headers, "X-API-Key": "k"}),
        client.post("/auth/logout", headers=headers),
    ]


def test_register_signs_in_and_login_works() -> None:
    created = register("Priya")
    assert created.status_code == 201
    assert client.get("/documents", headers=bearer(created.json()["token"])).status_code == 200

    again = login("priya")  # names are not case-sensitive
    assert again.status_code == 200
    assert again.json()["username"] == "Priya"
    assert again.json()["token"] != created.json()["token"]


def test_duplicate_username_is_refused_whatever_the_case() -> None:
    register("priya")
    response = register("PRIYA", "another password")
    assert response.status_code == 409
    assert response.json()["detail"] == "That username is taken."


def test_wrong_password_and_unknown_user_get_the_same_answer() -> None:
    register("priya")
    wrong = login("priya", "wrong password")
    unknown = login("nobody", "wrong password")
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json() == {"detail": "Wrong username or password."}


@pytest.mark.parametrize(
    ("username", "password"),
    [("ab", PASSWORD), ("has space", PASSWORD), ("priya", "short"), ("priya", "x" * 129)],
    ids=["short-name", "bad-name", "short-password", "long-password"],
)
def test_weak_or_odd_credentials_are_refused(username: str, password: str) -> None:
    response = register(username, password)
    assert response.status_code == 400
    assert password not in response.text


@pytest.mark.parametrize(
    "body", [{"password": "hunter2hunter2"}, {"username": "a", "password": ["hunter2hunter2"]}]
)
def test_a_rejected_request_does_not_repeat_the_password(body: dict) -> None:
    response = client.post("/auth/register", json=body)
    assert response.status_code == 422
    assert "hunter2" not in response.text


def test_password_and_token_are_stored_only_as_hashes() -> None:
    token = register("priya").json()["token"]
    register("ravi")  # same password, different salt
    database = sqlite3.connect(config.USERS_DB)
    users = database.execute("SELECT * FROM users WHERE username IN ('priya', 'ravi')").fetchall()
    tokens = database.execute("SELECT * FROM tokens").fetchall()
    database.close()

    assert PASSWORD not in str(users) and PASSWORD.encode().hex() not in str(users)
    assert users[0][2] != users[1][2] and users[0][3] != users[1][3]
    assert token not in str(tokens)


@pytest.mark.parametrize(
    "headers",
    [{}, bearer("made-up"), {"Authorization": "made-up"}, {"X-Session-ID": "session-alice-000001"}],
    ids=["none", "unknown-token", "no-scheme", "old-session-header"],
)
def test_a_missing_or_unknown_token_is_refused_everywhere(headers: dict[str, str]) -> None:
    for response in protected_calls(headers):
        assert response.status_code == 401, response.request.url
        assert response.headers["WWW-Authenticate"] == "Bearer"
        assert response.json()["detail"] == "Please sign in."


def test_an_expired_token_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(config, "TOKEN_HOURS", -1)
    for response in protected_calls(new_user("priya")):
        assert response.status_code == 401


def test_logout_ends_only_that_sign_in() -> None:
    first = new_user("priya")
    second = bearer(login("priya").json()["token"])

    assert client.post("/auth/logout", headers=first).status_code == 204
    assert client.get("/documents", headers=first).status_code == 401
    assert client.get("/documents", headers=second).status_code == 200


def test_the_page_can_read_the_sign_in_header_across_origins() -> None:
    response = client.get("/documents", headers={"Origin": config.FRONTEND_ORIGINS[0]})
    assert "WWW-Authenticate" in response.headers["access-control-expose-headers"]


def test_one_user_cannot_list_delete_or_ask_about_anothers_documents() -> None:
    priya, ravi = new_user("priya"), new_user("ravi")
    pdf = ("secret.pdf", make_pdf(["The door code is 4821."]), "application/pdf")
    client.post("/documents", files=[("files", pdf)], headers=priya)
    [document] = client.get("/documents", headers=priya).json()["documents"]

    # Claiming to be someone else in a header changes nothing: only the token counts.
    claim = {**ravi, "X-Session-ID": "priya", "X-User-ID": "priya"}
    assert client.get("/documents", headers=claim).json()["documents"] == []
    assert client.delete(f"/documents/{document['document_id']}", headers=claim).status_code == 404

    def never(*args: object) -> str:
        raise AssertionError("The model must not be called: Ravi has no documents.")

    app.dependency_overrides[get_provider] = lambda: never
    try:
        answer = client.post(
            "/ask",
            json={"question": "What is the door code?"},
            headers={**claim, "X-API-Key": "key"},
        ).json()
    finally:
        app.dependency_overrides.clear()
    assert answer["found"] is False and answer["passages"] == []
    assert "4821" not in str(answer)

    # Once Ravi has a document of their own, search still returns only theirs.
    other = ("mine.pdf", make_pdf(["Ravi keeps a bicycle."]), "application/pdf")
    client.post("/documents", files=[("files", other)], headers=ravi)
    sent: list[str] = []

    def record(*args: object) -> str:
        sent.append(str(args[3]))
        return '{"found": false, "answer": "", "sources": []}'

    app.dependency_overrides[get_provider] = lambda: record
    try:
        client.post(
            "/ask",
            json={"question": "What is the door code?"},
            headers={**ravi, "X-API-Key": "key"},
        )
    finally:
        app.dependency_overrides.clear()
    assert "4821" not in sent[0] and "secret.pdf" not in sent[0]
    assert len(client.get("/documents", headers=priya).json()["documents"]) == 1


def test_a_missing_data_folder_is_created(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "USERS_DB", str(tmp_path / "new" / "users.db"))
    assert accounts.register("first-user", "password-123") is not None
