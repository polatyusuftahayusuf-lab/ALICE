"""Speech-to-text provider abstractions for ALICE."""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from collections import deque
from typing import Any, Deque

from core.logger import get_logger


class SpeechToTextProvider(ABC):
    """Base interface for STT providers such as Whisper, Vosk, or local models."""

    name: str

    @abstractmethod
    def transcribe(self, audio: Any) -> str:
        """Convert audio input to text."""


class MockSpeechToTextProvider(SpeechToTextProvider):
    """Deterministic STT provider for tests and manual development."""

    name = "mock"

    def __init__(self, responses: list[str] | None = None) -> None:
        self._responses: Deque[str] = deque(responses or [])

    def transcribe(self, audio: Any) -> str:
        if isinstance(audio, str) and audio.strip():
            return audio.strip()
        if self._responses:
            return self._responses.popleft()
        raise ValueError("Mock STT needs text audio input or a queued response.")


class LocalSpeechToTextProvider(SpeechToTextProvider):
    """Placeholder for future local STT engines."""

    name = "local"

    def transcribe(self, audio: Any) -> str:
        raise NotImplementedError("Local speech-to-text provider is not implemented yet.")


class SpeechToText:
    """Manage STT providers and expose a stable transcribe interface."""

    def __init__(
        self,
        provider_name: str = "local",
        providers: dict[str, SpeechToTextProvider] | None = None,
        logger: logging.Logger | None = None,
    ) -> None:
        self.logger = logger or get_logger(self.__class__.__name__)
        self._providers = providers or {
            "local": LocalSpeechToTextProvider(),
            "mock": MockSpeechToTextProvider(),
        }
        self._provider_name = provider_name

    def set_provider(self, provider_name: str) -> None:
        """Select the active STT provider."""
        if provider_name not in self._providers:
            raise KeyError(f"STT provider is not registered: {provider_name}")
        self._provider_name = provider_name
        self.logger.info("STT provider set to: %s", provider_name)

    def register_provider(self, provider: SpeechToTextProvider) -> None:
        """Register or replace an STT provider."""
        self._providers[provider.name] = provider
        self.logger.debug("Registered STT provider: %s", provider.name)

    def transcribe(self, audio: Any) -> str:
        """Convert audio to text using the active provider."""
        provider = self._providers.get(self._provider_name)
        if provider is None:
            raise KeyError(f"STT provider is not registered: {self._provider_name}")

        self.logger.debug("Transcribing audio with STT provider: %s", provider.name)
        text = provider.transcribe(audio)
        if not text.strip():
            raise ValueError("STT provider returned empty text.")
        return text.strip()


SpeechToTextEngine = SpeechToText
