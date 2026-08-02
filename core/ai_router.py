"""AI provider routing and fallback logic for ALICE."""

from __future__ import annotations

import logging

from config.settings import AISettings
from core.logger import get_logger
from core.providers import GeminiProvider, LocalLLMProvider, OpenAICompatibleProvider
from core.providers.base_provider import AIProviderError, BaseAIProvider, ProviderResponse
from core.providers.openai_compatible_provider import OpenRouterProvider


class AIRouter:
    """Route prompts to the active AI provider with fallback support."""

    def __init__(
        self,
        settings: AISettings,
        logger: logging.Logger | None = None,
    ) -> None:
        self.settings = settings
        self.logger = logger or get_logger(self.__class__.__name__)
        self._providers: dict[str, BaseAIProvider] = {}
        self._active_provider_name = settings.default_provider

    @classmethod
    def from_settings(cls, settings: AISettings) -> "AIRouter":
        """Create a router and register built-in provider shells."""
        router = cls(settings=settings)

        if "openai" in settings.providers:
            router.register_provider(OpenAICompatibleProvider(settings.providers["openai"]))
        if "openrouter" in settings.providers:
            router.register_provider(OpenRouterProvider(settings.providers["openrouter"]))
        if "gemini" in settings.providers:
            router.register_provider(GeminiProvider(settings.providers["gemini"]))
        if "local" in settings.providers:
            router.register_provider(LocalLLMProvider(settings.providers["local"]))

        return router

    def register_provider(self, provider: BaseAIProvider) -> None:
        """Register or replace a provider."""
        self._providers[provider.name] = provider
        self.logger.debug("Registered AI provider: %s", provider.name)

    def set_active_provider(self, name: str) -> None:
        """Set the preferred provider for future requests."""
        if name not in self._providers:
            raise KeyError(f"AI provider is not registered: {name}")

        self._active_provider_name = name
        self.logger.info("Active AI provider set to: %s", name)

    def active_provider_name(self) -> str:
        """Return the active provider name."""
        return self._active_provider_name

    def provider_names(self) -> list[str]:
        """Return registered provider names."""
        return sorted(self._providers.keys())

    def available_provider_names(self) -> list[str]:
        """Return providers that are currently usable."""
        return sorted(
            name for name, provider in self._providers.items() if provider.is_available()
        )

    def generate(
        self,
        prompt: str,
        provider_name: str | None = None,
    ) -> ProviderResponse:
        """Generate text using the requested provider, active provider, or fallback."""
        if not prompt.strip():
            raise ValueError("Prompt cannot be empty.")

        errors: list[str] = []
        for provider in self._candidate_providers(provider_name):
            if not provider.is_available():
                errors.append(f"{provider.name}: unavailable")
                continue

            try:
                self.logger.debug("Routing prompt to provider: %s", provider.name)
                return provider.generate(prompt)
            except Exception as exc:
                self.logger.exception("AI provider failed: %s", provider.name)
                errors.append(f"{provider.name}: {exc}")

        raise AIProviderError(
            "No AI provider could generate a response. "
            f"Tried: {', '.join(errors) if errors else 'none'}"
        )

    def _candidate_providers(
        self,
        requested_provider_name: str | None,
    ) -> list[BaseAIProvider]:
        ordered_names: list[str] = []
        for name in (requested_provider_name, self._active_provider_name):
            if name and name not in ordered_names:
                ordered_names.append(name)

        for name in self._providers:
            if name not in ordered_names:
                ordered_names.append(name)

        providers: list[BaseAIProvider] = []
        for name in ordered_names:
            provider = self._providers.get(name)
            if provider is None:
                self.logger.warning("AI provider is not registered: %s", name)
                continue
            providers.append(provider)
        return providers
