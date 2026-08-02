"""Tests for the ALICE voice pipeline."""

from __future__ import annotations

import unittest

from core.command_router import CommandResult
from voice.speech_to_text import MockSpeechToTextProvider, SpeechToText
from voice.text_to_speech import MockTextToSpeechProvider, TextToSpeech
from voice.voice_manager import VoiceManager


class FakeAssistant:
    """Minimal assistant double for voice pipeline tests."""

    def handle_command(self, message: str) -> CommandResult:
        return CommandResult(
            success=True,
            intent="test_intent",
            skill="test",
            data={"message": f"handled: {message}"},
        )


class VoiceTestCase(unittest.TestCase):
    def test_mock_stt_returns_text_input(self) -> None:
        stt = SpeechToText(
            provider_name="mock",
            providers={"mock": MockSpeechToTextProvider()},
        )

        self.assertEqual(stt.transcribe("CPU durumumu göster"), "CPU durumumu göster")

    def test_mock_tts_processes_text(self) -> None:
        provider = MockTextToSpeechProvider()
        tts = TextToSpeech(provider_name="mock", providers={"mock": provider})

        spoken = tts.speak("Merhaba")

        self.assertEqual(spoken, "Merhaba")
        self.assertEqual(provider.spoken_texts, ["Merhaba"])

    def test_voice_pipeline_is_manual_and_config_guarded(self) -> None:
        voice_manager = VoiceManager(
            stt=SpeechToText(
                provider_name="mock",
                providers={"mock": MockSpeechToTextProvider()},
            ),
            tts=TextToSpeech(
                provider_name="mock",
                providers={"mock": MockTextToSpeechProvider()},
            ),
            enabled=False,
        )

        with self.assertRaises(RuntimeError):
            voice_manager.process_audio("CPU durumumu göster", FakeAssistant())

    def test_voice_pipeline_processes_enabled_manual_audio(self) -> None:
        voice_manager = VoiceManager(
            stt=SpeechToText(
                provider_name="mock",
                providers={"mock": MockSpeechToTextProvider()},
            ),
            tts=TextToSpeech(
                provider_name="mock",
                providers={"mock": MockTextToSpeechProvider()},
            ),
            enabled=True,
        )

        result = voice_manager.process_audio("RAM kullanımımı kontrol et", FakeAssistant())

        self.assertEqual(result.transcript, "RAM kullanımımı kontrol et")
        self.assertTrue(result.command_result.success)
        self.assertEqual(result.spoken_text, "handled: RAM kullanımımı kontrol et")


if __name__ == "__main__":
    unittest.main()
