from pathlib import Path

from config.settings import SettingsLoader
from core.logger import configure_logging
from core.assistant import AliceAssistant


root = Path(".").resolve()

settings = SettingsLoader(root).load()

configure_logging(settings.logging)

alice = AliceAssistant(settings)

alice.memory.initialize()
alice.skill_manager.load_skills()


tests = [
    "Sistem bilgisini göster",
    "RAM kullanımımı kontrol et",
    "Bunu hatırla: favori editörüm VS Code",
    "Benim editörüm neydi?"
]


for command in tests:
    print("\nSen:", command)

    result = alice.handle_command(command)

    print("ALICE:", result)
