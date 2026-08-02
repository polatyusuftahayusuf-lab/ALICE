"""Automatic skill discovery and execution for ALICE."""

from __future__ import annotations

import importlib
import inspect
import logging
from pathlib import Path
from types import ModuleType
from typing import Any

from config.settings import Settings
from core.ai_engine import AIEngine
from core.logger import get_logger
from core.memory import MemoryManager
from core.security import SecurityManager
from skills.base import Skill, SkillContext


class SkillManager:
    """Discover, load, list, and execute ALICE skills.

    A skill is a Python class that inherits from ``skills.base.Skill`` and lives
    in the ``skills`` package. This keeps the plugin model simple: adding a new
    folder with a skill module is enough for ALICE to discover it on startup.
    """

    def __init__(
        self,
        skills_path: Path,
        settings: Settings,
        ai_engine: AIEngine,
        memory: MemoryManager,
        security: SecurityManager,
        logger: logging.Logger | None = None,
    ) -> None:
        self.skills_path = skills_path
        self.settings = settings
        self.ai_engine = ai_engine
        self.memory = memory
        self.security = security
        self.logger = logger or get_logger(self.__class__.__name__)
        self._skills: dict[str, Skill] = {}

    def discover_skill_modules(self) -> list[str]:
        """Return import paths for candidate skill modules."""
        if not self.skills_path.exists():
            self.logger.warning("Skills path does not exist: %s", self.skills_path)
            return []

        modules: list[str] = []
        for path in sorted(self.skills_path.rglob("*.py")):
            if self._should_skip_path(path):
                continue

            module_name = self._module_name_from_path(path)
            if module_name is not None:
                modules.append(module_name)

        return modules

    def load_skills(self) -> list[str]:
        """Discover and load all available skills.

        Returns the names of successfully loaded skills.
        """
        loaded: list[str] = []
        for module_name in self.discover_skill_modules():
            try:
                module = importlib.import_module(module_name)
            except Exception:
                self.logger.exception("Failed to import skill module: %s", module_name)
                continue

            loaded.extend(self._load_from_module(module))

        return sorted(loaded)

    def register_skill(self, skill: Skill) -> None:
        """Register a skill instance and inject its runtime context."""
        if not skill.name or skill.name == "base":
            raise ValueError("Skill must define a unique non-base name.")

        if skill.name in self._skills:
            self.logger.warning("Skill %r is already loaded; replacing it.", skill.name)

        context = SkillContext(
            settings=self.settings,
            ai_engine=self.ai_engine,
            memory=self.memory,
            security=self.security,
            logger=get_logger(f"skills.{skill.name}"),
        )
        skill.setup(context)
        self._skills[skill.name] = skill
        self.logger.info("Loaded skill: %s", skill.name)

    def list_skills(self) -> list[str]:
        """Return active skill names."""
        return sorted(self._skills.keys())

    def get_skill(self, name: str) -> Skill | None:
        """Return an active skill by name."""
        return self._skills.get(name)

    def execute_skill(self, name: str, **kwargs: Any) -> Any:
        """Execute an active skill by name."""
        skill = self.get_skill(name)
        if skill is None:
            raise KeyError(f"Skill is not loaded: {name}")

        try:
            self.logger.debug("Executing skill: %s", name)
            return skill.execute(**kwargs)
        except Exception:
            self.logger.exception("Skill execution failed: %s", name)
            raise

    def _load_from_module(self, module: ModuleType) -> list[str]:
        loaded: list[str] = []
        for _, obj in inspect.getmembers(module, inspect.isclass):
            if not self._is_skill_class(obj):
                continue

            try:
                skill = obj()
                self.register_skill(skill)
                loaded.append(skill.name)
            except Exception:
                self.logger.exception(
                    "Failed to initialize skill class: %s.%s",
                    module.__name__,
                    obj.__name__,
                )

        return loaded

    def _module_name_from_path(self, path: Path) -> str | None:
        try:
            relative = path.relative_to(self.skills_path.parent)
        except ValueError:
            self.logger.warning("Ignoring skill outside package path: %s", path)
            return None

        return ".".join(relative.with_suffix("").parts)

    @staticmethod
    def _is_skill_class(obj: type[Any]) -> bool:
        return issubclass(obj, Skill) and obj is not Skill

    @staticmethod
    def _should_skip_path(path: Path) -> bool:
        return path.name in {"__init__.py", "base.py"} or "__pycache__" in path.parts
