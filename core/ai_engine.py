"""AI provider abstraction layer for ALICE."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from config.settings import AISettings
from core.ai_router import AIRouter
from core.providers.base_provider import ProviderResponse


@dataclass(frozen=True)
class AIMessage:
    role: str
    content: str


@dataclass(frozen=True)
class AIResponse:
    content: str
    provider: str
    model: str | None = None


class AIProvider(ABC):
    """Base interface for Gemini, OpenRouter, local LLMs, and future providers."""

    name: str

    @abstractmethod
    def generate(self, messages: list[AIMessage]) -> AIResponse:
        """Generate a response from a list of chat messages."""


class AIEngine:
    """Backward-compatible facade over the v0.4 AI router."""

    def __init__(self, settings: AISettings, router: AIRouter | None = None) -> None:
        self.settings = settings
        self.router = router
        self._providers: dict[str, AIProvider] = {}

    def register_provider(self, provider: AIProvider) -> None:
        self._providers[provider.name] = provider

    def provider_names(self) -> list[str]:
        if self.router is not None:
            return self.router.provider_names()
        return sorted(self._providers.keys())

    def generate(
        self,
        prompt: str,
        provider_name: str | None = None,
    ) -> AIResponse:
        if self.router is not None:
            response = self.router.generate(prompt, provider_name=provider_name)
            return self._from_provider_response(response)

        selected_provider = provider_name or self.settings.default_provider
        provider = self._providers.get(selected_provider)
        if provider is None:
            raise RuntimeError(
                f"AI provider is not registered: {selected_provider!r}. "
                "Register a provider before generating responses."
            )

        return provider.generate([AIMessage(role="user", content=prompt)])

    @staticmethod
    def _from_provider_response(response: ProviderResponse) -> AIResponse:
        return AIResponse(
            content=response.content,
            provider=response.provider,
            model=response.model,
        )
