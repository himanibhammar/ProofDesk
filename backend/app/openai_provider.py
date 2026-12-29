"""OpenAI, through the Responses API."""

import openai

from app import config
from app.llm import ProviderError, connection_error, status_error, strict_schema, timeout_error

# Always OpenAI itself: an OPENAI_BASE_URL on the server must not receive users' keys.
BASE_URL = "https://api.openai.com/v1"


def _to_provider_error(error: Exception) -> ProviderError:
    """Turn an SDK error into a clear message without copying any of its text."""
    if isinstance(error, openai.APITimeoutError):  # a kind of APIConnectionError: check first
        return timeout_error("OpenAI")
    if isinstance(error, openai.APIConnectionError):
        return connection_error("OpenAI")
    if isinstance(error, openai.APIStatusError):
        if error.code == "model_not_found":  # can arrive as 400 as well as 404
            return status_error("OpenAI", 404)
        # A 429 for an empty account is not fixed by waiting.
        if error.status_code == 429 and (
            error.type == "insufficient_quota" or error.code == "credit_balance_exhausted"
        ):
            return ProviderError("OpenAI reports no quota left for this key. Check billing.", 429)
        return status_error("OpenAI", error.status_code)
    return ProviderError("The request to OpenAI failed.", 502)


def generate(api_key: str, model: str, system_prompt: str, user_prompt: str, schema: dict) -> str:
    """Send one stateless request and return the reply text (expected to be JSON)."""
    try:
        # A new client per request, so one user's key is never reused for another.
        with openai.OpenAI(
            api_key=api_key,
            base_url=BASE_URL,
            organization="",  # not the server's OPENAI_ORG_ID
            project="",  # not the server's OPENAI_PROJECT_ID
            timeout=config.PROVIDER_TIMEOUT_SECONDS,
            max_retries=1,
        ) as client:
            response = client.responses.create(
                model=model,
                instructions=system_prompt,
                input=user_prompt,
                text={
                    "format": {
                        "type": "json_schema",
                        "name": "proofdesk_answer",
                        "schema": strict_schema(schema),
                        "strict": True,
                    }
                },
                store=False,  # the default is true: do not keep the question and excerpts
            )
    except Exception as error:
        # "from None" keeps the original error, which may hold details, out of logs.
        raise _to_provider_error(error) from None

    if response.status == "incomplete":
        raise ProviderError("OpenAI's answer was cut off. Try a narrower question.", 502)
    parts = [part for item in response.output if item.type == "message" for part in item.content]
    if any(part.type == "refusal" for part in parts):
        raise ProviderError("OpenAI declined to answer this request.", 502)
    return response.output_text
