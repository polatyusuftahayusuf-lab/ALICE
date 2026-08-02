"""Tests for settings and .env support."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from config.settings import SettingsLoader


class SettingsLoaderTestCase(unittest.TestCase):
    def test_loads_dotenv_without_overriding_existing_environment(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            project_root = Path(temp_dir)
            (project_root / "config").mkdir()
            (project_root / ".env").write_text(
                "OPENAI_API_KEY=from-dotenv\nGEMINI_API_KEY=from-dotenv\n",
                encoding="utf-8",
            )
            (project_root / "config" / "config.json").write_text(
                """
                {
                  "ai": {
                    "default_provider": "openai",
                    "providers": {
                      "openai": {
                        "enabled": true,
                        "model": "test-model",
                        "api_key_env": "OPENAI_API_KEY"
                      }
                    }
                  }
                }
                """,
                encoding="utf-8",
            )

            original_openai = os.environ.pop("OPENAI_API_KEY", None)
            original_gemini = os.environ.get("GEMINI_API_KEY")
            os.environ["GEMINI_API_KEY"] = "from-shell"
            try:
                settings = SettingsLoader(project_root).load()

                self.assertEqual(os.environ["OPENAI_API_KEY"], "from-dotenv")
                self.assertEqual(os.environ["GEMINI_API_KEY"], "from-shell")
                self.assertEqual(settings.ai.default_provider, "openai")
            finally:
                os.environ.pop("OPENAI_API_KEY", None)
                if original_openai is not None:
                    os.environ["OPENAI_API_KEY"] = original_openai
                if original_gemini is None:
                    os.environ.pop("GEMINI_API_KEY", None)
                else:
                    os.environ["GEMINI_API_KEY"] = original_gemini


if __name__ == "__main__":
    unittest.main()
