"""OpenAI-compatible provider infrastructure."""

from __future__ import annotations

from core.providers.base_provider import AIProviderError, BaseAIProvider, ProviderResponse


class OpenAICompatibleProvider(BaseAIProvider):
    """Provider for OpenAI-compatible HTTP APIs such as OpenAI and OpenRouter."""

    name = "openai"

    def generate(self, prompt: str) -> ProviderResponse:
        """Generate text using an OpenAI-compatible API.

        Real HTTP integration will be added in a later version. For now this
        method validates availability and exposes a stable provider boundary.
        """
        if not self.is_available():
            raise AIProviderError(f"{self.name} provider is not available.")
        if not prompt.strip():
            raise ValueError("Prompt cannot be empty.")

        raise AIProviderError(
            f"{self.name} provider transport is not implemented yet."
        )


class OpenRouterProvider(OpenAICompatibleProvider):
    """OpenRouter provider using the OpenAI-compatible contract."""

    name = "openrouter"
