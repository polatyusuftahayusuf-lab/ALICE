"""Manual voice pipeline for ALICE."""

from __future__ import annotations

import logging
from dataclasses import asdict, dataclass
from typing import Any, Protocol

from core.command_router import CommandResult
from core.logger import get_logger
from voice.speech_to_text import SpeechToText
from voice.text_to_speech import TextToSpeech


class CommandHandler(Protocol):
    """Assistant command handling protocol used by VoiceManager."""

    def handle_command(self, message: str) -> CommandResult:
        """Handle a text command and return a command result."""


@dataclass(frozen=True)
class VoicePipelineResult:
    """Result of a single manual voice interaction."""

    transcript: str
    command_result: CommandResult
    spoken_text: str

    def to_dict(self) -> dict[str, Any]:
        """Return a serializable representation."""
        return {
            "transcript": self.transcript,
            "command_result": self.command_result.to_dict(),
            "spoken_text": self.spoken_text,
        }


class VoiceManager:
    """Coordinate STT, assistant command handling, and TTS output.

    VoiceManager never starts recording on its own. Call ``process_audio`` or a
    future explicit recording method only after user action.
    """

    def __init__(
        self,
        stt: SpeechToText,
        tts: TextToSpeech,
        enabled: bool = False,
        logger: logging.Logger | None = None,
    ) -> None:
        self.stt = stt
        self.tts = tts
        self.enabled = enabled
        self.logger = logger or get_logger(self.__class__.__name__)

    def process_audio(
        self,
        audio: Any,
        assistant: CommandHandler,
    ) -> VoicePipelineResult:
        """Run one manual voice input through the assistant pipeline."""
        if not self.enabled:
            raise RuntimeError("Voice pipeline is disabled in configuration.")

        transcript = self.transcribe(audio)
        command_result = assistant.handle_command(transcript)
        response_text = self._format_response(command_result)
        spoken_text = self.speak(response_text)
        return VoicePipelineResult(
            transcript=transcript,
            command_result=command_result,
            spoken_text=spoken_text,
        )

    def transcribe(self, audio: Any) -> str:
        """Convert user-provided audio input to text."""
        self.logger.debug("Voice pipeline transcribe requested.")
        return self.stt.transcribe(audio)

    def speak(self, text: str) -> str:
        """Speak a response using TTS."""
        self.logger.debug("Voice pipeline speak requested.")
        return self.tts.speak(text)

    @staticmethod
    def _format_response(command_result: CommandResult) -> str:
        if not command_result.success:
            return command_result.error or "Komut işlenemedi."

        data = command_result.data
        if hasattr(data, "value"):
            return str(data.value)
        if isinstance(data, list):
            if not data:
                return "Hafızada eşleşen bilgi bulunamadı."
            return ", ".join(str(getattr(item, "value", item)) for item in data)
        if isinstance(data, dict):
            return str(data.get("message") or data)
        return str(data)
