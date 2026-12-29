"""What every AI provider looks like to the rest of the app."""

from collections.abc import Callable

# (api_key, model, system_prompt, user_prompt, json_schema) -> the model's reply text
Provider = Callable[[str, str, str, str, dict], str]


class ProviderError(Exception):
    """A provider failure with a message that is safe to show: no key, no raw error."""

    def __init__(self, message: str, status_code: int) -> None:
        super().__init__(message)
        self.status_code = status_code  # the HTTP status our API answers with
