"""Tests for Linux system control skill."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from config.settings import ApplicationsSettings, Settings
from core.ai_engine import AIEngine
from core.memory import MemoryManager
from core.security import SecurityManager
from core.skill_manager import SkillManager
from skills.system.system_skill import SystemSkill


class SystemSkillTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.settings = Settings(
            applications=ApplicationsSettings(
                applications={
                    "testapp": "true",
                }
            )
        )
        self.memory = MemoryManager(Path(self.temp_dir.name) / "alice.db")
        self.memory.initialize()
        self.skill_manager = SkillManager(
            skills_path=Path("skills"),
            settings=self.settings,
            ai_engine=AIEngine(self.settings.ai),
            memory=self.memory,
            security=SecurityManager(self.settings.security),
        )
        self.skill = SystemSkill()
        self.skill_manager.register_skill(self.skill)

    def tearDown(self) -> None:
        self.memory.close()
        self.temp_dir.cleanup()

    def test_system_info_returns_linux_status(self) -> None:
        result = self.skill.execute(intent="system_info", entities={})

        self.assertEqual(result["status"], "ok")
        self.assertIn("operating_system", result["system"])
        self.assertIn("kernel", result["system"])
        self.assertIn("memory_used_percent", result["system"])
        self.assertIn("disk_used_percent", result["system"])

    def test_safe_application_open_uses_whitelist(self) -> None:
        result = self.skill.execute(
            intent="open_application",
            entities={"application": "testapp"},
        )

        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["command"], ("true",))

    def test_dangerous_commands_are_blocked(self) -> None:
        with self.assertRaises(PermissionError):
            self.skill._run_whitelisted_command(("rm", "-rf", "/"))  # noqa: SLF001

        result = self.skill.execute(
            intent="shutdown",
            entities={"action": "shutdown"},
        )

        self.assertEqual(result["status"], "confirmation_required")
        self.assertFalse(result["approved"])


if __name__ == "__main__":
    unittest.main()
