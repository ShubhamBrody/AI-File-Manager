"""Chat history persistence."""

from __future__ import annotations

import time
from typing import Any

from src.db.database import Database


class ConversationStore:
    """Persists chat conversations and messages."""

    def __init__(self, db: Database):
        self.db = db

    def create_conversation(self, title: str | None = None) -> int:
        """Create a new conversation. Returns conversation ID."""
        self.db.execute(
            "INSERT INTO conversations (created_at, title) VALUES (?, ?)",
            (time.time(), title or f"Chat {time.strftime('%Y-%m-%d %H:%M')}"),
        )
        self.db.commit()
        row = self.db.fetchone("SELECT last_insert_rowid() as id")
        return row["id"] if row else 0

    def add_message(
        self,
        conversation_id: int,
        role: str,
        content: str,
        metadata: str | None = None,
    ) -> int:
        """Add a message to a conversation. Returns message ID."""
        self.db.execute(
            """INSERT INTO messages (conversation_id, role, content, timestamp, metadata)
               VALUES (?, ?, ?, ?, ?)""",
            (conversation_id, role, content, time.time(), metadata),
        )
        self.db.commit()
        row = self.db.fetchone("SELECT last_insert_rowid() as id")
        return row["id"] if row else 0

    def get_messages(
        self, conversation_id: int, limit: int = 50
    ) -> list[dict[str, Any]]:
        """Get messages for a conversation, most recent first."""
        rows = self.db.fetchall(
            """SELECT * FROM messages
               WHERE conversation_id = ?
               ORDER BY timestamp DESC LIMIT ?""",
            (conversation_id, limit),
        )
        return [dict(r) for r in reversed(rows)]

    def get_recent_context(
        self, conversation_id: int, n: int = 10
    ) -> list[dict[str, str]]:
        """Get the last N messages formatted for LLM context."""
        rows = self.db.fetchall(
            """SELECT role, content FROM messages
               WHERE conversation_id = ?
               ORDER BY timestamp DESC LIMIT ?""",
            (conversation_id, n),
        )
        return [{"role": r["role"], "content": r["content"]} for r in reversed(rows)]

    def list_conversations(self, limit: int = 20) -> list[dict[str, Any]]:
        """List recent conversations."""
        rows = self.db.fetchall(
            "SELECT * FROM conversations ORDER BY created_at DESC LIMIT ?",
            (limit,),
        )
        return [dict(r) for r in rows]

    def delete_conversation(self, conversation_id: int) -> None:
        """Delete a conversation and all its messages."""
        self.db.execute(
            "DELETE FROM conversations WHERE id = ?", (conversation_id,)
        )
        self.db.commit()
