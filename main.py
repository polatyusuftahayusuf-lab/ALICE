"""Command-line entry point for ALICE."""

from __future__ import annotations

from pathlib import Path

from config.settings import SettingsLoader
from core.assistant import AliceAssistant
from core.logger import configure_logging, get_logger


def main() -> int:
    """Start ALICE from the terminal."""
    project_root = Path(__file__).resolve().parent
    settings = SettingsLoader(project_root=project_root).load()
    configure_logging(settings.logging)

    logger = get_logger(__name__)
    logger.debug("Starting ALICE with config: %s", settings.safe_dict())

    assistant = AliceAssistant(settings=settings)
    assistant.start()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
