"""Anthropic, through the Messages API."""

import anthropic

from app import config
from app.llm import ProviderError, connection_error, status_error, strict_schema, timeout_error

# Always Anthropic itself: an ANTHROPIC_BASE_URL on the server must not receive users' keys.
BASE_URL = "https://api.anthropic.com"
# Room for the answer, and for the model's thinking, which counts towards the same limit.
MAX_TOKENS = 8000


def _to_provider_error(error: Exception) -> ProviderError:
    """Turn an SDK error into a clear message without copying any of its text."""
    if isinstance(error, anthropic.APITimeoutError):  # a kind of APIConnectionError: check first
        return timeout_error("Anthropic")
    if isinstance(error, anthropic.APIConnectionError):
        return connection_error("Anthropic")
    if isinstance(error, anthropic.APIStatusError):
        if error.status_code == 402:
            return ProviderError("Anthropic reports a billing problem for this key.", 429)
        if error.status_code == 400:
            # A reached spending limit also arrives as 400.
            return ProviderError(
                "Anthropic rejected the request. Check the model name and your account's "
                "credit or spending limit.",
                400,
            )
        return status_error("Anthropic", error.status_code)
    return ProviderError("The request to Anthropic failed.", 502)


def generate(api_key: str, model: str, system_prompt: str, user_prompt: str, schema: dict) -> str:
    """Send one stateless request and return the reply text (expected to be JSON)."""
    try:
        # A new client per request, so one user's key is never reused for another.
        with anthropic.Anthropic(
            api_key=api_key,
            base_url=BASE_URL,
            timeout=config.PROVIDER_TIMEOUT_SECONDS,
            max_retries=1,
        ) as client:
            message = client.messages.create(
                model=model,
                max_tokens=MAX_TOKENS,
                system=system_prompt,
                messages=[{"role": "user", "content": user_prompt}],
                output_config={"format": {"type": "json_schema", "schema": strict_schema(schema)}},
            )
    except Exception as error:
        # "from None" keeps the original error, which may hold details, out of logs.
        raise _to_provider_error(error) from None

    if message.stop_reason == "refusal":
        raise ProviderError("Anthropic declined to answer this request.", 502)
    if message.stop_reason in ("max_tokens", "model_context_window_exceeded"):
        raise ProviderError("Anthropic's answer was cut off. Try a narrower question.", 502)
    # Thinking blocks may come first, so pick out the text.
    return "".join(block.text for block in message.content if block.type == "text")
