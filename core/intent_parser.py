"""Rule-based user intent parsing for ALICE."""

from __future__ import annotations

import logging
import re
from dataclasses import asdict, dataclass, field
from typing import Any

from core.logger import get_logger


@dataclass(frozen=True)
class ParsedIntent:
    """Structured representation of a user command."""

    intent: str
    skill: str
    confidence: float
    entities: dict[str, Any] = field(default_factory=dict)
    raw_text: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Return a dictionary representation for logs, tests, and APIs."""
        return asdict(self)


class IntentParser:
    """Parse user messages into skill-routing intents.

    The current implementation is intentionally rule-based. The class boundary
    is designed so a future AI-backed parser can implement the same ``parse``
    method without changing command routing.
    """

    def __init__(self, logger: logging.Logger | None = None) -> None:
        self.logger = logger or get_logger(self.__class__.__name__)

    def parse(self, message: str) -> ParsedIntent:
        """Analyze a user message and return a parsed intent."""
        normalized = self._normalize(message)
        if not normalized:
            raise ValueError("User message cannot be empty.")

        parsed = (
            self._parse_memory_save(message, normalized)
            or self._parse_memory_search(message, normalized)
            or self._parse_open_application(message, normalized)
            or self._parse_list_processes(message, normalized)
            or self._parse_shutdown(message, normalized)
            or self._parse_system_info(message, normalized)
            or self._parse_system_status(message, normalized)
            or ParsedIntent(
                intent="unknown",
                skill="",
                confidence=0.0,
                raw_text=message,
            )
        )
        self.logger.debug("Parsed intent: %s", parsed.to_dict())
        return parsed

    def _parse_system_status(
        self,
        raw_message: str,
        normalized: str,
    ) -> ParsedIntent | None:
        system_words = {"sistem", "system", "cpu", "ram", "bellek", "memory"}
        status_words = {"durum", "durumu", "kullanim", "kullanimi", "kontrol", "goster"}

        if not any(word in normalized for word in system_words):
            return None
        if not any(word in normalized for word in status_words):
            return None

        requested_metrics: list[str] = []
        if "cpu" in normalized:
            requested_metrics.append("cpu")
        if any(word in normalized for word in {"ram", "bellek", "memory"}):
            requested_metrics.append("ram")
        if not requested_metrics:
            requested_metrics = ["system", "cpu", "ram"]

        return ParsedIntent(
            intent="system_status",
            skill="system",
            confidence=0.95,
            entities={"metrics": requested_metrics},
            raw_text=raw_message,
        )

    def _parse_system_info(
        self,
        raw_message: str,
        normalized: str,
    ) -> ParsedIntent | None:
        if "sistem" not in normalized and "system" not in normalized:
            return None
        if not any(word in normalized for word in {"bilgi", "bilgisi", "info", "ozet", "ozeti"}):
            return None

        return ParsedIntent(
            intent="system_info",
            skill="system",
            confidence=0.95,
            entities={},
            raw_text=raw_message,
        )

    def _parse_list_processes(
        self,
        raw_message: str,
        normalized: str,
    ) -> ParsedIntent | None:
        if not any(word in normalized for word in {"process", "surec", "surecleri", "uygulama", "uygulamalari"}):
            return None
        if not any(word in normalized for word in {"listele", "goster", "calisan", "çalışan"}):
            return None

        return ParsedIntent(
            intent="list_processes",
            skill="system",
            confidence=0.9,
            entities={},
            raw_text=raw_message,
        )

    def _parse_open_application(
        self,
        raw_message: str,
        normalized: str,
    ) -> ParsedIntent | None:
        if not any(word in normalized for word in {"ac", "baslat", "calistir"}):
            return None

        aliases = {
            "vs code": {"vs code", "vscode", "code"},
            "vscode": {"vscode", "vs code", "code"},
            "steam": {"steam"},
            "firefox": {"firefox"},
            "browser": {"browser", "tarayici", "brave"},
        }
        for app_name, words in aliases.items():
            if any(word in normalized for word in words):
                return ParsedIntent(
                    intent="open_application",
                    skill="system",
                    confidence=0.9,
                    entities={"application": app_name},
                    raw_text=raw_message,
                )
        return None

    def _parse_shutdown(
        self,
        raw_message: str,
        normalized: str,
    ) -> ParsedIntent | None:
        if not any(word in normalized for word in {"kapat", "shutdown", "yeniden baslat", "restart", "reboot"}):
            return None
        if not any(word in normalized for word in {"bilgisayar", "bilgisayari", "sistem", "pc", "makine", "shutdown", "reboot"}):
            return None

        action = "reboot" if any(word in normalized for word in {"yeniden baslat", "restart", "reboot"}) else "shutdown"
        return ParsedIntent(
            intent="shutdown",
            skill="system",
            confidence=0.9,
            entities={"action": action},
            raw_text=raw_message,
        )

    def _parse_memory_save(
        self,
        raw_message: str,
        normalized: str,
    ) -> ParsedIntent | None:
        if "hatirla" not in normalized and "hafizana al" not in normalized:
            return None

        value = self._extract_after_marker(raw_message, ["Bunu hatırla:", "bunu hatırla:", "hatırla:", "Hatırla:"])
        if value is None:
            value = re.sub(r"(?i)\b(bunu\s+)?hat[ıi]rla\b[:\s]*", "", raw_message).strip()

        if not value:
            return None

        key = self._infer_memory_key(value)
        return ParsedIntent(
            intent="memory_save",
            skill="memory",
            confidence=0.9,
            entities={
                "key": key,
                "value": value,
                "category": "user",
            },
            raw_text=raw_message,
        )

    def _parse_memory_search(
        self,
        raw_message: str,
        normalized: str,
    ) -> ParsedIntent | None:
        search_words = {"neydi", "neydi?", "hatirliyor", "hatirliyorsun", "hatirla"}
        if not any(word in normalized for word in search_words):
            return None

        query = self._infer_memory_query(normalized)
        if query is None:
            return None

        return ParsedIntent(
            intent="memory_search",
            skill="memory",
            confidence=0.85,
            entities={
                "query": query,
                "category": "user",
            },
            raw_text=raw_message,
        )

    @staticmethod
    def _normalize(message: str) -> str:
        normalized = message.strip().lower()
        replacements = str.maketrans(
            {
                "ı": "i",
                "ğ": "g",
                "ü": "u",
                "ş": "s",
                "ö": "o",
                "ç": "c",
            }
        )
        return normalized.translate(replacements)

    @staticmethod
    def _extract_after_marker(message: str, markers: list[str]) -> str | None:
        for marker in markers:
            if marker in message:
                return message.split(marker, 1)[1].strip()
        return None

    @staticmethod
    def _infer_memory_key(value: str) -> str:
        normalized = IntentParser._normalize(value)
        patterns = {
            "editor": {"editor", "editorum", "editör", "editörüm"},
            "username": {"adim", "ismim", "kullanici adim"},
        }
        for key, words in patterns.items():
            if any(word in normalized for word in words):
                return key

        words = re.findall(r"[\wçğıöşüÇĞİÖŞÜ]+", normalized)
        return "_".join(words[:3]) if words else "memory"

    @staticmethod
    def _infer_memory_query(normalized: str) -> str | None:
        if any(word in normalized for word in {"editor", "editorum", "editorum?", "editorum neydi"}):
            return "editor"
        if any(word in normalized for word in {"adim", "ismim", "kullanici adim"}):
            return "username"

        cleaned = re.sub(r"\b(benim|neydi|ne|hatirliyor|hatirliyorsun|muydun|mi)\b", "", normalized)
        words = [word for word in re.findall(r"\w+", cleaned) if len(word) > 2]
        return words[0] if words else None
