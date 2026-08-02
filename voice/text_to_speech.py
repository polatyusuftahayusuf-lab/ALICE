"""Text-to-speech provider abstractions for ALICE."""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod

from core.logger import get_logger


class TextToSpeechProvider(ABC):
    """Base interface for TTS providers such as Piper, Coqui TTS, or local engines."""

    name: str

    @abstractmethod
    def speak(self, text: str) -> str:
        """Speak text and return the handled text."""


class TerminalTextToSpeechProvider(TextToSpeechProvider):
    """Terminal fallback TTS provider."""

    name = "terminal"

    def speak(self, text: str) -> str:
        if not text.strip():
            raise ValueError("Text to speak cannot be empty.")
        print(text)
        return text


class LocalTextToSpeechProvider(TerminalTextToSpeechProvider):
    """Placeholder local TTS provider using terminal output until audio exists."""

    name = "local"


class MockTextToSpeechProvider(TextToSpeechProvider):
    """TTS provider that records spoken text for tests."""

    name = "mock"

    def __init__(self) -> None:
        self.spoken_texts: list[str] = []

    def speak(self, text: str) -> str:
        if not text.strip():
            raise ValueError("Text to speak cannot be empty.")
        self.spoken_texts.append(text)
        return text


class TextToSpeech:
    """Manage TTS providers and expose a stable speak interface."""

    def __init__(
        self,
        provider_name: str = "local",
        providers: dict[str, TextToSpeechProvider] | None = None,
        logger: logging.Logger | None = None,
    ) -> None:
        self.logger = logger or get_logger(self.__class__.__name__)
        self._providers = providers or {
            "local": LocalTextToSpeechProvider(),
            "terminal": TerminalTextToSpeechProvider(),
            "mock": MockTextToSpeechProvider(),
        }
        self._provider_name = provider_name

    def set_provider(self, provider_name: str) -> None:
        """Select the active TTS provider."""
        if provider_name not in self._providers:
            raise KeyError(f"TTS provider is not registered: {provider_name}")
        self._provider_name = provider_name
        self.logger.info("TTS provider set to: %s", provider_name)

    def register_provider(self, provider: TextToSpeechProvider) -> None:
        """Register or replace a TTS provider."""
        self._providers[provider.name] = provider
        self.logger.debug("Registered TTS provider: %s", provider.name)

    def speak(self, text: str) -> str:
        """Speak text using the active provider."""
        provider = self._providers.get(self._provider_name)
        if provider is None:
            raise KeyError(f"TTS provider is not registered: {self._provider_name}")

        self.logger.debug("Speaking text with TTS provider: %s", provider.name)
        return provider.speak(text)


TextToSpeechEngine = TextToSpeech
