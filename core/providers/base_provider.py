"""Base AI provider contract."""

from __future__ import annotations

import logging
import os
from abc import ABC, abstractmethod
from dataclasses import dataclass

from config.settings import AIProviderSettings
from core.logger import get_logger


class AIProviderError(RuntimeError):
    """Raised when an AI provider cannot complete a request."""


@dataclass(frozen=True)
class ProviderResponse:
    """Normalized response returned by every provider."""

    content: str
    provider: str
    model: str


class BaseAIProvider(ABC):
    """Common contract for all ALICE AI providers."""

    name: str

    def __init__(
        self,
        settings: AIProviderSettings,
        logger: logging.Logger | None = None,
    ) -> None:
        self.settings = settings
        self.logger = logger or get_logger(f"providers.{self.name}")

    @abstractmethod
    def generate(self, prompt: str) -> ProviderResponse:
        """Generate text from a prompt."""

    def is_available(self) -> bool:
        """Return whether the provider is configured enough to be used."""
        if not self.settings.enabled:
            return False

        if self.settings.api_key_env is None:
            return True

        return bool(os.getenv(self.settings.api_key_env))

    @property
    def model(self) -> str:
        """Return the configured model name."""
        return self.settings.model or "unknown-model"

    def _api_key(self) -> str | None:
        if self.settings.api_key_env is None:
            return None
        return os.getenv(self.settings.api_key_env)
