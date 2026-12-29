"""OpenAI and Anthropic, using the real SDKs with a fake network underneath."""

import json
from functools import partial

import anthropic
import httpx2
import openai
import pytest

from app import anthropic_provider, openai_provider
from app.answering import ModelAnswer
from app.llm import ProviderError
from app.main import app, get_provider
from app.providers import PROVIDERS
from test_ask import HEADERS, SESSION, add_document, ask

KEY = "fake-key-for-tests-456"
SCHEMA = ModelAnswer.model_json_schema()
REPLY = '{"found": false, "answer": "no", "sources": []}'


def openai_reply(content: list[dict] | None = None, status: str = "completed") -> dict:
    content = content or [{"type": "output_text", "text": REPLY, "annotations": []}]
    message = {"type": "message", "id": "m", "role": "assistant", "status": status, "content": content}
    return {
        "id": "r", "object": "response", "created_at": 0, "model": "x", "status": status,
        "output": [message], "parallel_tool_calls": False, "tool_choice": "auto", "tools": [],
    }


def anthropic_reply(stop_reason: str = "end_turn") -> dict:
    content = [
        {"type": "thinking", "thinking": "hmm", "signature": "s"},
        {"type": "text", "text": REPLY},
    ]
    return {
        "id": "m", "type": "message", "role": "assistant", "model": "x", "content": content,
        "stop_reason": stop_reason, "usage": {"input_tokens": 1, "output_tokens": 1},
    }


def fake_network(monkeypatch: pytest.MonkeyPatch, name: str, handler) -> list[httpx2.Request]:
    """Make the real SDK client send its requests to `handler`, and record them."""
    seen: list[httpx2.Request] = []

    def record(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return handler(request)

    module, attribute = (openai, "OpenAI") if name == "openai" else (anthropic, "Anthropic")
    client = httpx2.Client(transport=httpx2.MockTransport(record))
    monkeypatch.setattr(module, attribute, partial(getattr(module, attribute), http_client=client))
    return seen


def generate(name: str) -> str:
    return PROVIDERS[name].generate(KEY, "some-model", "system text", "user text", SCHEMA)


def test_openai_request(monkeypatch: pytest.MonkeyPatch) -> None:
    # Settings of the server's owner must not apply to a user's key.
    monkeypatch.setenv("OPENAI_BASE_URL", "https://elsewhere.example/v1")
    monkeypatch.setenv("OPENAI_ORG_ID", "org-of-the-server")
    monkeypatch.setenv("OPENAI_PROJECT_ID", "project-of-the-server")
    seen = fake_network(monkeypatch, "openai", lambda r: httpx2.Response(200, json=openai_reply()))

    assert generate("openai") == REPLY
    [request] = seen
    assert str(request.url) == "https://api.openai.com/v1/responses"
    assert request.headers["authorization"] == f"Bearer {KEY}"
    assert "of-the-server" not in str(dict(request.headers.items()))
    body = json.loads(request.content)
    assert (body["model"], body["instructions"], body["input"]) == (
        "some-model", "system text", "user text",
    )
    assert body["store"] is False
    schema_format = body["text"]["format"]
    assert (schema_format["type"], schema_format["strict"]) == ("json_schema", True)
    assert schema_format["schema"]["additionalProperties"] is False
    assert schema_format["schema"]["$defs"]["Source"]["additionalProperties"] is False


def test_anthropic_request(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANTHROPIC_BASE_URL", "https://elsewhere.example")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "key-of-the-server")
    monkeypatch.setenv("ANTHROPIC_AUTH_TOKEN", "token-of-the-server")
    seen = fake_network(monkeypatch, "anthropic", lambda r: httpx2.Response(200, json=anthropic_reply()))

    assert generate("anthropic") == REPLY  # the thinking block is skipped
    [request] = seen
    assert str(request.url) == "https://api.anthropic.com/v1/messages"
    assert request.headers["authorization"] == f"Bearer {KEY}"
    assert "of-the-server" not in str(dict(request.headers.items()))
    assert "x-api-key" not in request.headers
    body = json.loads(request.content)
    assert (body["model"], body["system"]) == ("some-model", "system text")
    assert body["messages"] == [{"role": "user", "content": "user text"}]
    assert body["max_tokens"] == anthropic_provider.MAX_TOKENS
    assert "temperature" not in body and "thinking" not in body
    output = body["output_config"]["format"]
    assert output["type"] == "json_schema"
    assert output["schema"]["$defs"]["Source"]["additionalProperties"] is False


def test_the_shared_schema_is_not_changed() -> None:
    assert "additionalProperties" not in ModelAnswer.model_json_schema()


@pytest.mark.parametrize(
    ("name", "status", "error", "expected_status", "words"),
    [
        ("openai", 401, {}, 401, "rejected the API key"),
        ("openai", 403, {}, 403, "not allowed"),
        ("openai", 404, {"code": "model_not_found"}, 400, "does not know that model"),
        ("openai", 400, {"code": "model_not_found"}, 400, "does not know that model"),
        ("openai", 400, {}, 400, "rejected the request"),
        ("openai", 429, {"code": "rate_limit_exceeded"}, 429, "quota or rate limit"),
        ("openai", 429, {"type": "insufficient_quota"}, 429, "no quota left"),
        ("openai", 500, {}, 502, "unavailable"),
        ("openai", 503, {"code": "server_is_overloaded"}, 503, "overloaded"),
        ("anthropic", 401, {"type": "authentication_error"}, 401, "rejected the API key"),
        ("anthropic", 402, {"type": "billing_error"}, 429, "billing problem"),
        ("anthropic", 403, {"type": "permission_error"}, 403, "not allowed"),
        ("anthropic", 404, {"type": "not_found_error"}, 400, "does not know that model"),
        ("anthropic", 400, {"type": "invalid_request_error"}, 400, "spending limit"),
        ("anthropic", 429, {"type": "rate_limit_error"}, 429, "quota or rate limit"),
        ("anthropic", 500, {"type": "api_error"}, 502, "unavailable"),
        ("anthropic", 504, {"type": "timeout_error"}, 504, "too long"),
        ("anthropic", 529, {"type": "overloaded_error"}, 503, "overloaded"),
    ],
)
def test_error_statuses_become_safe_messages(
    monkeypatch: pytest.MonkeyPatch,
    name: str,
    status: int,
    error: dict,
    expected_status: int,
    words: str,
) -> None:
    body = {"type": "error", "error": {**error, "message": f"raw detail {KEY}"}}
    headers = {"retry-after-ms": "1"}  # keeps the SDK's one retry quick
    seen = fake_network(
        monkeypatch, name, lambda r: httpx2.Response(status, json=body, headers=headers)
    )
    with pytest.raises(ProviderError) as caught:
        generate(name)

    assert caught.value.status_code == expected_status
    assert words in str(caught.value)
    assert KEY not in str(caught.value) and "raw detail" not in str(caught.value)
    assert caught.value.__suppress_context__
    assert len(seen) <= 2  # at most one retry


@pytest.mark.parametrize("name", ["openai", "anthropic"])
@pytest.mark.parametrize(
    ("failure", "expected_status", "words"),
    [(httpx2.ReadTimeout, 504, "too long"), (httpx2.ConnectError, 502, "Could not reach")],
)
def test_timeouts_and_connection_failures(
    monkeypatch: pytest.MonkeyPatch, name: str, failure: type, expected_status: int, words: str
) -> None:
    def fail(request: httpx2.Request) -> httpx2.Response:
        raise failure(f"raw detail {KEY}", request=request)

    fake_network(monkeypatch, name, fail)
    with pytest.raises(ProviderError) as caught:
        generate(name)
    assert (caught.value.status_code, KEY in str(caught.value)) == (expected_status, False)
    assert words in str(caught.value)


@pytest.mark.parametrize(
    ("name", "reply", "words"),
    [
        ("openai", openai_reply([{"type": "refusal", "refusal": "no"}]), "declined"),
        ("openai", openai_reply(status="incomplete"), "cut off"),
        ("anthropic", anthropic_reply("refusal"), "declined"),
        ("anthropic", anthropic_reply("max_tokens"), "cut off"),
    ],
)
def test_refused_or_cut_off_replies(
    monkeypatch: pytest.MonkeyPatch, name: str, reply: dict, words: str
) -> None:
    fake_network(monkeypatch, name, lambda r: httpx2.Response(200, json=reply))
    with pytest.raises(ProviderError, match=words):
        generate(name)


@pytest.mark.parametrize("name", ["openai", "anthropic"])
def test_ask_uses_the_chosen_provider_and_the_same_verification(
    monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    add_document()

    def answer(request: httpx2.Request) -> httpx2.Response:
        # A quote that is not in the document: it must be refused for every provider.
        text = json.dumps(
            {"found": True, "answer": "UNPROVEN", "sources": [{"chunk_id": "x", "quote": "no"}]}
        )
        if name == "openai":
            reply = openai_reply([{"type": "output_text", "text": text, "annotations": []}])
        else:
            reply = anthropic_reply()
            reply["content"] = [{"type": "text", "text": text}]
        return httpx2.Response(200, json=reply)

    seen = fake_network(monkeypatch, name, answer)
    body = ask(provider=name).json()

    assert (body["found"], body["sources"], body["dropped_sources"]) == (False, [], 1)
    assert "UNPROVEN" not in body["answer"]
    assert json.loads(seen[0].content)["model"] == PROVIDERS[name].default_model


@pytest.mark.parametrize(
    ("name", "label"), [("gemini", "Gemini"), ("openai", "OpenAI"), ("anthropic", "Anthropic")]
)
def test_missing_key_names_the_provider(name: str, label: str) -> None:
    response = ask(SESSION, provider=name)
    assert response.status_code == 401
    assert response.json()["detail"] == f"Enter your {label} API key."


def test_unknown_provider_is_rejected_without_echoing_the_key() -> None:
    response = ask(HEADERS, provider="someone-else")
    assert response.status_code == 422
    assert HEADERS["X-API-Key"] not in response.text


def test_each_provider_gets_its_own_adapter() -> None:
    from app import gemini
    from app.main import AskRequest

    chosen = {n: get_provider(AskRequest(question="q", provider=n)) for n in PROVIDERS}
    assert chosen == {
        "gemini": gemini.generate,
        "openai": openai_provider.generate,
        "anthropic": anthropic_provider.generate,
    }
    assert get_provider(AskRequest(question="q")) is gemini.generate
    assert app.dependency_overrides == {}
