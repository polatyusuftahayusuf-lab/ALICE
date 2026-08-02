"""Tests for the SQLite memory manager."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from core.memory import MemoryManager


class MemoryManagerTestCase(unittest.TestCase):
    def test_save_and_get_memory(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            memory = MemoryManager(Path(temp_dir) / "alice.db")
            memory.initialize()

            saved = memory.save_memory(
                key="username",
                value="Yusuf",
                category="user",
            )
            loaded = memory.get_memory("username")

            self.assertEqual(saved.key, "username")
            self.assertIsNotNone(loaded)
            self.assertEqual(loaded.value, "Yusuf")
            self.assertEqual(loaded.category, "user")

            memory.close()


if __name__ == "__main__":
    unittest.main()
