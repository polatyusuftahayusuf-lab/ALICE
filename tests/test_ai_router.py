"""Tests for AI router provider selection and fallback."""

from __future__ import annotations

import unittest

from config.settings import AISettings, AIProviderSettings
from core.ai_router import AIRouter
from core.providers.base_provider import AIProviderError, BaseAIProvider, ProviderResponse


class UnavailableProvider(BaseAIProvider):
    name = "unavailable"

    def generate(self, prompt: str) -> ProviderResponse:
        raise AIProviderError("should not be called")

    def is_available(self) -> bool:
        return False


class WorkingProvider(BaseAIProvider):
    name = "working"

    def generate(self, prompt: str) -> ProviderResponse:
        return ProviderResponse(
            content=f"ok: {prompt}",
            provider=self.name,
            model=self.model,
        )

    def is_available(self) -> bool:
        return True


class AIRouterTestCase(unittest.TestCase):
    def test_falls_back_to_available_provider(self) -> None:
        settings = AISettings(default_provider="unavailable", providers={})
        router = AIRouter(settings)
        router.register_provider(UnavailableProvider(AIProviderSettings(enabled=True)))
        router.register_provider(WorkingProvider(AIProviderSettings(enabled=True, model="test")))

        response = router.generate("hello")

        self.assertEqual(response.provider, "working")
        self.assertEqual(response.content, "ok: hello")

    def test_active_provider_can_be_selected(self) -> None:
        settings = AISettings(default_provider="working", providers={})
        router = AIRouter(settings)
        router.register_provider(WorkingProvider(AIProviderSettings(enabled=True)))

        router.set_active_provider("working")

        self.assertEqual(router.active_provider_name(), "working")
        self.assertEqual(router.available_provider_names(), ["working"])


if __name__ == "__main__":
    unittest.main()
