"""Local LLM provider infrastructure."""

from __future__ import annotations

from core.providers.base_provider import AIProviderError, BaseAIProvider, ProviderResponse


class LocalLLMProvider(BaseAIProvider):
    """Provider boundary for local LLM runtimes such as Ollama or llama.cpp."""

    name = "local"

    def generate(self, prompt: str) -> ProviderResponse:
        """Generate text using a local LLM runtime.

        The runtime transport is intentionally left for a later implementation.
        """
        if not self.is_available():
            raise AIProviderError("Local LLM provider is not available.")
        if not prompt.strip():
            raise ValueError("Prompt cannot be empty.")

        raise AIProviderError("Local LLM provider transport is not implemented yet.")
