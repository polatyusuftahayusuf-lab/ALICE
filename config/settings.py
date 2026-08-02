"""Application settings loader.

Settings are loaded from config/config.json and can be overridden with
environment variables. This module intentionally avoids a heavy dependency so
the project can boot cleanly in a fresh Python environment.
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class AppSettings:
    name: str = "ALICE"
    environment: str = "development"
    debug: bool = False


@dataclass(frozen=True)
class AIProviderSettings:
    enabled: bool = False
    model: str = ""
    api_key_env: str | None = None
    base_url: str | None = None


@dataclass(frozen=True)
class AISettings:
    default_provider: str = "none"
    providers: dict[str, AIProviderSettings] = field(default_factory=dict)


@dataclass(frozen=True)
class LoggingSettings:
    level: str = "INFO"
    file: Path | None = None


@dataclass(frozen=True)
class SecuritySettings:
    require_confirmation: bool = True
    allow_shell_execution: bool = False


@dataclass(frozen=True)
class MemorySettings:
    backend: str = "in_memory"


@dataclass(frozen=True)
class VoiceSettings:
    enabled: bool = False
    stt_provider: str = "local"
    tts_provider: str = "local"


@dataclass(frozen=True)
class ApplicationsSettings:
    applications: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Settings:
    app: AppSettings = field(default_factory=AppSettings)
    ai: AISettings = field(default_factory=AISettings)
    logging: LoggingSettings = field(default_factory=LoggingSettings)
    security: SecuritySettings = field(default_factory=SecuritySettings)
    memory: MemorySettings = field(default_factory=MemorySettings)
    voice: VoiceSettings = field(default_factory=VoiceSettings)
    applications: ApplicationsSettings = field(default_factory=ApplicationsSettings)

    def safe_dict(self) -> dict[str, Any]:
        """Return settings suitable for logs without secret values."""
        return asdict(self)


class SettingsLoader:
    """Load ALICE settings from JSON and environment variables."""

    def __init__(self, project_root: Path, config_path: Path | None = None) -> None:
        self.project_root = project_root
        self.config_path = config_path or project_root / "config" / "config.json"

    def load(self) -> Settings:
        self._load_dotenv()
        raw = self._read_config()

        app = AppSettings(
            name=os.getenv("ALICE_APP_NAME", raw.get("app", {}).get("name", "ALICE")),
            environment=os.getenv(
                "ALICE_ENVIRONMENT",
                raw.get("app", {}).get("environment", "development"),
            ),
            debug=self._env_bool("ALICE_DEBUG", raw.get("app", {}).get("debug", False)),
        )

        ai = self._load_ai_settings(raw.get("ai", {}))
        logging = self._load_logging_settings(raw.get("logging", {}))
        security = SecuritySettings(
            require_confirmation=self._env_bool(
                "ALICE_REQUIRE_CONFIRMATION",
                raw.get("security", {}).get("require_confirmation", True),
            ),
            allow_shell_execution=self._env_bool(
                "ALICE_ALLOW_SHELL_EXECUTION",
                raw.get("security", {}).get("allow_shell_execution", False),
            ),
        )
        memory = MemorySettings(
            backend=os.getenv(
                "ALICE_MEMORY_BACKEND",
                raw.get("memory", {}).get("backend", "in_memory"),
            )
        )
        voice = self._load_voice_settings(raw.get("voice", {}))
        applications = ApplicationsSettings(
            applications={
                str(name): str(command)
                for name, command in raw.get("applications", {}).items()
            }
        )

        return Settings(
            app=app,
            ai=ai,
            logging=logging,
            security=security,
            memory=memory,
            voice=voice,
            applications=applications,
        )

    def _read_config(self) -> dict[str, Any]:
        if not self.config_path.exists():
            return {}

        with self.config_path.open("r", encoding="utf-8") as config_file:
            return json.load(config_file)

    def _load_ai_settings(self, raw_ai: dict[str, Any]) -> AISettings:
        providers: dict[str, AIProviderSettings] = {}
        for name, values in raw_ai.get("providers", {}).items():
            env_prefix = f"ALICE_AI_{name.upper()}"
            providers[name] = AIProviderSettings(
                enabled=self._env_bool(
                    f"{env_prefix}_ENABLED",
                    values.get("enabled", False),
                ),
                model=os.getenv(f"{env_prefix}_MODEL", values.get("model", "")),
                api_key_env=values.get("api_key_env"),
                base_url=os.getenv(f"{env_prefix}_BASE_URL", values.get("base_url")),
            )

        default_provider = os.getenv(
            "ALICE_AI_DEFAULT_PROVIDER",
            raw_ai.get("default_provider", "none"),
        )
        return AISettings(default_provider=default_provider, providers=providers)

    def _load_logging_settings(self, raw_logging: dict[str, Any]) -> LoggingSettings:
        log_file = os.getenv("ALICE_LOG_FILE", raw_logging.get("file"))
        return LoggingSettings(
            level=os.getenv("ALICE_LOG_LEVEL", raw_logging.get("level", "INFO")),
            file=(self.project_root / log_file).resolve() if log_file else None,
        )

    def _load_voice_settings(self, raw_voice: dict[str, Any]) -> VoiceSettings:
        return VoiceSettings(
            enabled=self._env_bool(
                "ALICE_VOICE_ENABLED",
                raw_voice.get("enabled", False),
            ),
            stt_provider=os.getenv(
                "ALICE_VOICE_STT_PROVIDER",
                raw_voice.get("stt_provider", "local"),
            ),
            tts_provider=os.getenv(
                "ALICE_VOICE_TTS_PROVIDER",
                raw_voice.get("tts_provider", "local"),
            ),
        )

    @staticmethod
    def _env_bool(name: str, default: bool) -> bool:
        value = os.getenv(name)
        if value is None:
            return bool(default)
        return value.strip().lower() in {"1", "true", "yes", "on"}

    def _load_dotenv(self) -> None:
        """Load simple KEY=VALUE pairs from .env without overriding the shell."""
        env_path = self.project_root / ".env"
        if not env_path.exists():
            return

        with env_path.open("r", encoding="utf-8") as env_file:
            for line in env_file:
                stripped = line.strip()
                if not stripped or stripped.startswith("#") or "=" not in stripped:
                    continue

                key, value = stripped.split("=", 1)
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                if key and key not in os.environ:
                    os.environ[key] = value
