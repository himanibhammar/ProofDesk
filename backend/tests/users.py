"""Users that conftest signs in for every test."""

TEST_USERS = ("uploader", "alice", "bob", "asker")


def token_for(user_id: str) -> str:
    return f"test-token-for-{user_id}"


def auth(user_id: str) -> dict[str, str]:
    """The headers of a signed-in request from this user."""
    return {"Authorization": f"Bearer {token_for(user_id)}"}
