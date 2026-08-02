from pathlib import Path

from config.settings import SettingsLoader
from core.logger import configure_logging
from core.assistant import AliceAssistant


root = Path(".").resolve()

settings = SettingsLoader(root).load()

configure_logging(settings.logging)

alice = AliceAssistant(settings)

response = alice.ai_router.generate(
    "Merhaba ALICE için kısa bir test mesajı yaz."
)

print(response)
