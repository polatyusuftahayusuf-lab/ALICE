"""Command routing from parsed intents to ALICE capabilities."""

from __future__ import annotations

import logging
from dataclasses import asdict, dataclass
from typing import Any

from core.intent_parser import IntentParser, ParsedIntent
from core.logger import get_logger
from core.memory import MemoryManager
from core.skill_manager import SkillManager


@dataclass(frozen=True)
class CommandResult:
    """Normalized command routing result."""

    success: bool
    intent: str
    skill: str
    data: Any = None
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Return a serializable representation."""
        return asdict(self)


class CommandRouter:
    """Route parsed user commands to skills or core services."""

    def __init__(
        self,
        intent_parser: IntentParser,
        skill_manager: SkillManager,
        memory: MemoryManager,
        logger: logging.Logger | None = None,
    ) -> None:
        self.intent_parser = intent_parser
        self.skill_manager = skill_manager
        self.memory = memory
        self.logger = logger or get_logger(self.__class__.__name__)

    def route(self, message: str) -> CommandResult:
        """Parse and execute a user message."""
        parsed_intent = self.intent_parser.parse(message)
        return self.route_intent(parsed_intent)

    def route_intent(self, parsed_intent: ParsedIntent) -> CommandResult:
        """Execute a previously parsed intent."""
        try:
            self.logger.debug("Routing intent: %s", parsed_intent.to_dict())
            if parsed_intent.intent == "unknown":
                return CommandResult(
                    success=False,
                    intent=parsed_intent.intent,
                    skill=parsed_intent.skill,
                    error="Intent could not be understood.",
                )

            if parsed_intent.skill == "memory":
                return self._route_memory(parsed_intent)

            data = self.skill_manager.execute_skill(
                parsed_intent.skill,
                intent=parsed_intent.intent,
                entities=parsed_intent.entities,
                raw_text=parsed_intent.raw_text,
            )
            return CommandResult(
                success=True,
                intent=parsed_intent.intent,
                skill=parsed_intent.skill,
                data=data,
            )
        except Exception as exc:
            self.logger.exception("Command routing failed.")
            return CommandResult(
                success=False,
                intent=parsed_intent.intent,
                skill=parsed_intent.skill,
                error=str(exc),
            )

    def _route_memory(self, parsed_intent: ParsedIntent) -> CommandResult:
        entities = parsed_intent.entities
        if parsed_intent.intent == "memory_save":
            memory = self.memory.save_memory(
                key=str(entities["key"]),
                value=str(entities["value"]),
                category=str(entities.get("category", "user")),
            )
            return CommandResult(
                success=True,
                intent=parsed_intent.intent,
                skill=parsed_intent.skill,
                data=memory,
            )

        if parsed_intent.intent == "memory_search":
            query = str(entities["query"])
            category = str(entities.get("category", "user"))
            memory = self.memory.get_memory(key=query, category=category)
            if memory is None:
                matches = self.memory.search_memory(
                    query=query,
                    category=category,
                    limit=5,
                )
                data: Any = matches
            else:
                data = memory

            return CommandResult(
                success=True,
                intent=parsed_intent.intent,
                skill=parsed_intent.skill,
                data=data,
            )

        raise ValueError(f"Unsupported memory intent: {parsed_intent.intent}")
