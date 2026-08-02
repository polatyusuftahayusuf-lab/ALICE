"""Persistent memory layer for ALICE."""

from __future__ import annotations

import logging
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from core.logger import get_logger


@dataclass(frozen=True)
class MemoryItem:
    """A single persisted memory record."""

    id: int
    key: str
    value: str
    category: str
    created_at: datetime
    updated_at: datetime


class MemoryManager:
    """Manage ALICE's persistent SQLite memory database."""

    def __init__(
        self,
        database_path: Path,
        logger: logging.Logger | None = None,
    ) -> None:
        self.database_path = database_path
        self.logger = logger or get_logger(self.__class__.__name__)
        self._connection: sqlite3.Connection | None = None

    def initialize(self) -> None:
        """Open the database connection and create required tables."""
        try:
            self.database_path.parent.mkdir(parents=True, exist_ok=True)
            self._connection = sqlite3.connect(self.database_path)
            self._connection.row_factory = sqlite3.Row
            self._create_schema()
            self.logger.info("Memory database ready: %s", self.database_path)
        except sqlite3.Error as exc:
            self.logger.exception("Failed to initialize memory database.")
            raise RuntimeError("Memory database initialization failed.") from exc

    def close(self) -> None:
        """Close the active database connection."""
        if self._connection is not None:
            self._connection.close()
            self._connection = None
            self.logger.debug("Memory database connection closed.")

    def save_memory(
        self,
        key: str,
        value: str,
        category: str = "general",
    ) -> MemoryItem:
        """Insert or update a memory by key and category."""
        self._validate_memory_input(key=key, value=value, category=category)
        now = self._utc_now()

        try:
            connection = self._get_connection()
            existing = self.get_memory(key=key, category=category)
            if existing is None:
                cursor = connection.execute(
                    """
                    INSERT INTO memories (key, value, category, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (key, value, category, now, now),
                )
                connection.commit()
                memory_id = int(cursor.lastrowid)
                self.logger.debug("Saved new memory: %s/%s", category, key)
                return MemoryItem(
                    id=memory_id,
                    key=key,
                    value=value,
                    category=category,
                    created_at=self._parse_datetime(now),
                    updated_at=self._parse_datetime(now),
                )

            connection.execute(
                """
                UPDATE memories
                SET value = ?, updated_at = ?
                WHERE id = ?
                """,
                (value, now, existing.id),
            )
            connection.commit()
            self.logger.debug("Updated memory: %s/%s", category, key)
            updated = self.get_memory(key=key, category=category)
            if updated is None:
                raise RuntimeError("Memory disappeared after update.")
            return updated
        except sqlite3.Error as exc:
            self.logger.exception("Failed to save memory: %s/%s", category, key)
            raise RuntimeError("Could not save memory.") from exc

    def get_memory(
        self,
        key: str,
        category: str | None = None,
    ) -> MemoryItem | None:
        """Return the newest memory matching a key and optional category."""
        if not key.strip():
            raise ValueError("Memory key cannot be empty.")

        try:
            connection = self._get_connection()
            if category is None:
                cursor = connection.execute(
                    """
                    SELECT * FROM memories
                    WHERE key = ?
                    ORDER BY updated_at DESC, id DESC
                    LIMIT 1
                    """,
                    (key,),
                )
            else:
                cursor = connection.execute(
                    """
                    SELECT * FROM memories
                    WHERE key = ? AND category = ?
                    ORDER BY updated_at DESC, id DESC
                    LIMIT 1
                    """,
                    (key, category),
                )

            row = cursor.fetchone()
            return self._row_to_memory(row) if row is not None else None
        except sqlite3.Error as exc:
            self.logger.exception("Failed to get memory: %s", key)
            raise RuntimeError("Could not get memory.") from exc

    def search_memory(
        self,
        query: str,
        category: str | None = None,
        limit: int = 20,
    ) -> list[MemoryItem]:
        """Search memories by key or value."""
        if not query.strip():
            raise ValueError("Search query cannot be empty.")
        if limit < 1:
            raise ValueError("Search limit must be greater than zero.")

        pattern = f"%{query}%"
        try:
            connection = self._get_connection()
            if category is None:
                cursor = connection.execute(
                    """
                    SELECT * FROM memories
                    WHERE key LIKE ? OR value LIKE ?
                    ORDER BY updated_at DESC, id DESC
                    LIMIT ?
                    """,
                    (pattern, pattern, limit),
                )
            else:
                cursor = connection.execute(
                    """
                    SELECT * FROM memories
                    WHERE category = ? AND (key LIKE ? OR value LIKE ?)
                    ORDER BY updated_at DESC, id DESC
                    LIMIT ?
                    """,
                    (category, pattern, pattern, limit),
                )
            return [self._row_to_memory(row) for row in cursor.fetchall()]
        except sqlite3.Error as exc:
            self.logger.exception("Failed to search memories: %s", query)
            raise RuntimeError("Could not search memories.") from exc

    def delete_memory(
        self,
        key: str,
        category: str | None = None,
    ) -> int:
        """Delete memories by key and optional category.

        Returns the number of deleted rows.
        """
        if not key.strip():
            raise ValueError("Memory key cannot be empty.")

        try:
            connection = self._get_connection()
            if category is None:
                cursor = connection.execute("DELETE FROM memories WHERE key = ?", (key,))
            else:
                cursor = connection.execute(
                    "DELETE FROM memories WHERE key = ? AND category = ?",
                    (key, category),
                )
            connection.commit()
            deleted_count = int(cursor.rowcount)
            self.logger.debug("Deleted %s memories for key: %s", deleted_count, key)
            return deleted_count
        except sqlite3.Error as exc:
            self.logger.exception("Failed to delete memory: %s", key)
            raise RuntimeError("Could not delete memory.") from exc

    def list_memories(
        self,
        category: str | None = None,
        limit: int = 100,
    ) -> list[MemoryItem]:
        """List recent memories."""
        if limit < 1:
            raise ValueError("List limit must be greater than zero.")

        try:
            connection = self._get_connection()
            if category is None:
                cursor = connection.execute(
                    """
                    SELECT * FROM memories
                    ORDER BY updated_at DESC, id DESC
                    LIMIT ?
                    """,
                    (limit,),
                )
            else:
                cursor = connection.execute(
                    """
                    SELECT * FROM memories
                    WHERE category = ?
                    ORDER BY updated_at DESC, id DESC
                    LIMIT ?
                    """,
                    (category, limit),
                )
            return [self._row_to_memory(row) for row in cursor.fetchall()]
        except sqlite3.Error as exc:
            self.logger.exception("Failed to list memories.")
            raise RuntimeError("Could not list memories.") from exc

    def remember(self, key: str, value: str, category: str = "general") -> MemoryItem:
        """Backward-compatible alias for save_memory()."""
        return self.save_memory(key=key, value=value, category=category)

    def list_items(self) -> list[MemoryItem]:
        """Backward-compatible alias for list_memories()."""
        return self.list_memories()

    def find_by_key(self, key: str) -> list[MemoryItem]:
        """Backward-compatible key lookup used by early skills."""
        memory = self.get_memory(key)
        return [memory] if memory is not None else []

    def _create_schema(self) -> None:
        connection = self._get_connection()
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                key TEXT NOT NULL,
                value TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'general',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(key, category)
            )
            """
        )
        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_memories_key_category
            ON memories (key, category)
            """
        )
        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_memories_category_updated
            ON memories (category, updated_at)
            """
        )
        connection.commit()

    def _get_connection(self) -> sqlite3.Connection:
        if self._connection is None:
            self.initialize()
        if self._connection is None:
            raise RuntimeError("Memory database connection is not available.")
        return self._connection

    @staticmethod
    def _row_to_memory(row: sqlite3.Row) -> MemoryItem:
        return MemoryItem(
            id=int(row["id"]),
            key=str(row["key"]),
            value=str(row["value"]),
            category=str(row["category"]),
            created_at=MemoryManager._parse_datetime(str(row["created_at"])),
            updated_at=MemoryManager._parse_datetime(str(row["updated_at"])),
        )

    @staticmethod
    def _validate_memory_input(key: str, value: str, category: str) -> None:
        if not key.strip():
            raise ValueError("Memory key cannot be empty.")
        if not value.strip():
            raise ValueError("Memory value cannot be empty.")
        if not category.strip():
            raise ValueError("Memory category cannot be empty.")

    @staticmethod
    def _utc_now() -> str:
        return datetime.now(tz=UTC).isoformat()

    @staticmethod
    def _parse_datetime(value: str) -> datetime:
        return datetime.fromisoformat(value)


MemoryStore = MemoryManager
