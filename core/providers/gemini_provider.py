"""Gemini provider infrastructure."""

from __future__ import annotations

from core.providers.base_provider import AIProviderError, BaseAIProvider, ProviderResponse


class GeminiProvider(BaseAIProvider):
    """Provider boundary for Google's Gemini models."""

    name = "gemini"

    def generate(self, prompt: str) -> ProviderResponse:
        """Generate text using Gemini.

        Real API integration will be added once transport dependencies are
        introduced.
        """
        if not self.is_available():
            raise AIProviderError("Gemini provider is not available.")
        if not prompt.strip():
            raise ValueError("Prompt cannot be empty.")

        raise AIProviderError("Gemini provider transport is not implemented yet.")
