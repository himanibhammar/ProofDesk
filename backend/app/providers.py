"""The providers a user can choose from."""

from dataclasses import dataclass

from app import anthropic_provider, config, gemini, openai_provider
from app.llm import Provider


@dataclass(frozen=True)
class ProviderInfo:
    label: str  # the company or product name shown in messages
    default_model: str
    generate: Provider


PROVIDERS = {
    "gemini": ProviderInfo("Gemini", config.GEMINI_MODEL, gemini.generate),
    "openai": ProviderInfo("OpenAI", config.OPENAI_MODEL, openai_provider.generate),
    "anthropic": ProviderInfo("Anthropic", config.ANTHROPIC_MODEL, anthropic_provider.generate),
}
