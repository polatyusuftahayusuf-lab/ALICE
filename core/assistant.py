"""Main assistant runtime."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from config.settings import Settings
from core.ai_engine import AIEngine
from core.ai_router import AIRouter
from core.command_router import CommandResult, CommandRouter
from core.intent_parser import IntentParser
from core.logger import get_logger
from core.memory import MemoryManager
from core.security import SecurityManager
from core.skill_manager import SkillManager
from skills.base import Skill
from voice.speech_to_text import SpeechToText
from voice.text_to_speech import TextToSpeech
from voice.voice_manager import VoiceManager, VoicePipelineResult


class AliceAssistant:
    """Coordinates ALICE core services and skills."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.logger = get_logger(self.__class__.__name__)
        project_root = Path(__file__).resolve().parents[1]
        self.memory = MemoryManager(
            database_path=project_root / "database" / "alice.db",
            logger=get_logger("MemoryManager"),
        )
        self.ai_router = AIRouter.from_settings(settings.ai)
        self.ai_engine = AIEngine(settings.ai, router=self.ai_router)
        self.security = SecurityManager(settings.security)
        self.intent_parser = IntentParser(logger=get_logger("IntentParser"))
        self.skill_manager = SkillManager(
            skills_path=project_root / "skills",
            settings=self.settings,
            ai_engine=self.ai_engine,
            memory=self.memory,
            security=self.security,
            logger=get_logger("SkillManager"),
        )
        self.command_router = CommandRouter(
            intent_parser=self.intent_parser,
            skill_manager=self.skill_manager,
            memory=self.memory,
            logger=get_logger("CommandRouter"),
        )
        self.voice_manager = VoiceManager(
            stt=SpeechToText(
                provider_name=settings.voice.stt_provider,
                logger=get_logger("SpeechToText"),
            ),
            tts=TextToSpeech(
                provider_name=settings.voice.tts_provider,
                logger=get_logger("TextToSpeech"),
            ),
            enabled=settings.voice.enabled,
            logger=get_logger("VoiceManager"),
        )

    def start(self) -> None:
        """Start the assistant."""
        self.logger.info("%s is starting.", self.settings.app.name)
        self.memory.initialize()
        self.logger.info(
            "AI router ready. active=%s available=%s registered=%s",
            self.ai_router.active_provider_name(),
            self.ai_router.available_provider_names(),
            self.ai_router.provider_names(),
        )
        self.logger.info(
            "Voice pipeline ready. enabled=%s stt=%s tts=%s",
            self.settings.voice.enabled,
            self.settings.voice.stt_provider,
            self.settings.voice.tts_provider,
        )
        loaded_skills = self.skill_manager.load_skills()
        loaded_message = ", ".join(loaded_skills) if loaded_skills else "none"
        print("Merhaba, ALICE başlatıldı.")
        print(f"Loaded skills: {loaded_message}")

    def register_skill(self, skill: Skill) -> None:
        """Register a skill instance."""
        self.skill_manager.register_skill(skill)

    def list_skills(self) -> list[str]:
        """Return registered skill names."""
        return self.skill_manager.list_skills()

    def get_skill(self, name: str) -> Skill | None:
        """Return a registered skill by name."""
        return self.skill_manager.get_skill(name)

    def run_skill(self, name: str, **kwargs: Any) -> Any:
        """Execute a registered skill by name."""
        return self.skill_manager.execute_skill(name, **kwargs)

    def handle_command(self, message: str) -> CommandResult:
        """Parse and route a user command."""
        return self.command_router.route(message)

    def handle_voice_input(self, audio: Any) -> VoicePipelineResult:
        """Run one manually supplied voice input through ALICE."""
        return self.voice_manager.process_audio(audio=audio, assistant=self)
