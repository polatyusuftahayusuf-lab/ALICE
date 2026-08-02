"""Base classes for ALICE skills."""

from __future__ import annotations

import logging
from abc import ABC
from dataclasses import dataclass
from typing import Any

from config.settings import Settings
from core.ai_engine import AIEngine
from core.memory import MemoryManager
from core.security import SecurityManager


@dataclass(frozen=True)
class SkillContext:
    settings: Settings
    ai_engine: AIEngine
    memory: MemoryManager
    security: SecurityManager
    logger: logging.Logger


class Skill(ABC):
    """Base class for every ALICE capability."""

    name: str = "base"
    description: str = "Base ALICE skill"

    def __init__(self) -> None:
        self.context: SkillContext | None = None

    def setup(self, context: SkillContext) -> None:
        self.context = context

    def can_handle(self, intent: str, payload: dict[str, Any] | None = None) -> bool:
        return False

    def handle(self, intent: str, payload: dict[str, Any] | None = None) -> Any:
        raise NotImplementedError(f"{self.name} cannot handle intent: {intent}")

    def execute(self, **kwargs: Any) -> Any:
        """Execute the skill directly.

        SkillManager uses this method as the stable plugin execution contract.
        Skills may still implement can_handle/handle later for intent routing.
        """
        raise NotImplementedError(f"{self.name} does not implement execute().")
