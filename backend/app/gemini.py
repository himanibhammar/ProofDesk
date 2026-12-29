"""Gemini, through Google's Interactions API."""

from google import genai
from google.genai import types

# The SDK has no public import for these classes; its version is pinned.
from google.genai import _interactions_errors as sdk_errors

from app import config
from app.llm import ProviderError


def _to_provider_error(error: Exception) -> ProviderError:
    """Turn an SDK error into a clear message without copying any of its text."""
    if isinstance(error, sdk_errors.APITimeoutError):
        return ProviderError("Gemini took too long to answer. Try again.", 504)
    if isinstance(error, sdk_errors.APIConnectionError):
        return ProviderError("Could not reach Gemini. Check your connection.", 502)

    status = getattr(error, "status_code", None)
    # A wrong key arrives as 400 with this reason, not as 401.
    if status == 401 or "API_KEY_INVALID" in str(getattr(error, "body", "")):
        return ProviderError("Gemini rejected the API key. Check the key.", 401)
    if status == 403:
        return ProviderError("This API key is not allowed to use that model or API.", 403)
    if status == 404:
        return ProviderError("Gemini does not know that model. Check the model name.", 400)
    if status == 429:
        return ProviderError("Gemini quota or rate limit reached. Wait or check your plan.", 429)
    if status == 504:
        return ProviderError("Gemini took too long to answer. Try again.", 504)
    if status == 503:
        return ProviderError(
            "The selected Gemini model is overloaded. Try again shortly or choose another model.",
            503,
        )
    if status is not None and status >= 500:
        return ProviderError("Gemini is unavailable right now. Try again shortly.", 502)
    if status == 400:
        return ProviderError("Gemini rejected the request. Check the model name.", 400)
    return ProviderError("The request to Gemini failed.", 502)


def generate(api_key: str, model: str, system_prompt: str, user_prompt: str, schema: dict) -> str:
    """Send one stateless request and return the reply text (expected to be JSON)."""
    options = types.HttpOptions(
        timeout=config.PROVIDER_TIMEOUT_SECONDS * 1000,  # milliseconds
        retry_options=types.HttpRetryOptions(attempts=2),
    )
    try:
        # A new client per request, so one user's key is never reused for another.
        with genai.Client(api_key=api_key, vertexai=False, http_options=options) as client:
            interaction = client.interactions.create(
                model=model,
                system_instruction=system_prompt,
                input=user_prompt,
                response_format={"type": "text", "mime_type": "application/json", "schema": schema},
                store=False,  # do not keep the question and excerpts on Google's side
            )
            return interaction.output_text or ""
    except Exception as error:
        # "from None" keeps the original error, which may hold details, out of logs.
        raise _to_provider_error(error) from None
