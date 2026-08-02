"""Tests for command parsing and routing."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from config.settings import Settings
from core.ai_engine import AIEngine
from core.command_router import CommandRouter
from core.intent_parser import IntentParser
from core.memory import MemoryManager
from core.security import SecurityManager
from core.skill_manager import SkillManager
from skills.system.system_skill import SystemSkill


class CommandRouterTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.settings = Settings()
        self.memory = MemoryManager(Path(self.temp_dir.name) / "alice.db")
        self.memory.initialize()
        self.skill_manager = SkillManager(
            skills_path=Path("skills"),
            settings=self.settings,
            ai_engine=AIEngine(self.settings.ai),
            memory=self.memory,
            security=SecurityManager(self.settings.security),
        )
        self.skill_manager.register_skill(SystemSkill())
        self.router = CommandRouter(
            intent_parser=IntentParser(),
            skill_manager=self.skill_manager,
            memory=self.memory,
        )

    def tearDown(self) -> None:
        self.memory.close()
        self.temp_dir.cleanup()

    def test_system_command_routes_to_system_skill(self) -> None:
        result = self.router.route("CPU durumumu göster")

        self.assertTrue(result.success)
        self.assertEqual(result.intent, "system_status")
        self.assertEqual(result.skill, "system")
        self.assertEqual(result.data["status"], "ok")
        self.assertIn("system", result.data)

    def test_memory_commands_save_and_search(self) -> None:
        save_result = self.router.route("Bunu hatırla: favori editörüm VS Code")
        search_result = self.router.route("Benim editörüm neydi?")

        self.assertTrue(save_result.success)
        self.assertEqual(save_result.intent, "memory_save")
        self.assertTrue(search_result.success)
        self.assertEqual(search_result.intent, "memory_search")
        self.assertEqual(search_result.data.value, "favori editörüm VS Code")


if __name__ == "__main__":
    unittest.main()
