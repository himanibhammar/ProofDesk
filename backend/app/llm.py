"""What every AI provider looks like to the rest of the app."""

from collections.abc import Callable

# (api_key, model, system_prompt, user_prompt, json_schema) -> the model's reply text
Provider = Callable[[str, str, str, str, dict], str]


class ProviderError(Exception):
    """A provider failure with a message that is safe to show: no key, no raw error."""

    def __init__(self, message: str, status_code: int) -> None:
        super().__init__(message)
        self.status_code = status_code  # the HTTP status our API answers with


def strict_schema(node: object) -> object:
    """Copy a JSON schema, forbidding extra keys in every object.

    OpenAI's and Anthropic's structured outputs require this. Every field of our schema
    is already required, which OpenAI also asks for.
    """
    if isinstance(node, list):
        return [strict_schema(item) for item in node]
    if not isinstance(node, dict):
        return node
    copy = {key: strict_schema(value) for key, value in node.items()}
    if copy.get("type") == "object":
        copy["additionalProperties"] = False
    return copy


def status_error(company: str, status: int) -> ProviderError:
    """The message for an HTTP error status, without any of the provider's own text."""
    if status == 401:
        return ProviderError(f"{company} rejected the API key. Check the key.", 401)
    if status == 403:
        return ProviderError("This API key is not allowed to use that model or API.", 403)
    if status == 404:
        return ProviderError(f"{company} does not know that model. Check the model name.", 400)
    if status == 429:
        return ProviderError(f"{company} quota or rate limit reached. Wait or check your plan.", 429)
    if status == 504:
        return timeout_error(company)
    if status in (503, 529):  # 529 is Anthropic's "overloaded"
        return ProviderError(
            f"The selected {company} model is overloaded. Try again shortly or choose another model.",
            503,
        )
    if status >= 500:
        return ProviderError(f"{company} is unavailable right now. Try again shortly.", 502)
    if status == 400:
        return ProviderError(f"{company} rejected the request. Check the model name.", 400)
    return ProviderError(f"The request to {company} failed.", 502)


def timeout_error(company: str) -> ProviderError:
    return ProviderError(f"{company} took too long to answer. Try again.", 504)


def connection_error(company: str) -> ProviderError:
    return ProviderError(f"Could not reach {company}. Check your connection.", 502)
