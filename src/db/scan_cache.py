"""Scan session tracking and cache invalidation."""

from __future__ import annotations

import time
from typing import Any

from src.db.database import Database
from src.utils.config import get


class ScanCache:
    """Manages scan session records and cache freshness checks."""

    def __init__(self, db: Database):
        self.db = db
        self.default_ttl: int = get("database.cache_ttl", 86400)

    def start_scan(self, root_path: str) -> int:
        """Record the start of a scan session. Returns session ID."""
        self.db.execute(
            """INSERT OR REPLACE INTO scan_sessions (root_path, started_at, status)
               VALUES (?, ?, 'running')""",
            (root_path, time.time()),
        )
        self.db.commit()
        row = self.db.fetchone(
            "SELECT id FROM scan_sessions WHERE root_path = ?", (root_path,)
        )
        return row["id"] if row else 0

    def finish_scan(self, root_path: str, file_count: int, total_size: int) -> None:
        """Mark a scan session as complete."""
        self.db.execute(
            """UPDATE scan_sessions
               SET finished_at = ?, file_count = ?, total_size = ?, status = 'done'
               WHERE root_path = ?""",
            (time.time(), file_count, total_size, root_path),
        )
        self.db.commit()

    def is_scan_fresh(self, root_path: str, ttl: int | None = None) -> bool:
        """Check if the cached scan for a root path is still valid."""
        ttl = ttl or self.default_ttl
        row = self.db.fetchone(
            "SELECT finished_at FROM scan_sessions WHERE root_path = ? AND status = 'done'",
            (root_path,),
        )
        if not row or row["finished_at"] is None:
            return False
        return (time.time() - row["finished_at"]) < ttl

    def get_scan_info(self, root_path: str) -> dict[str, Any] | None:
        """Get scan session info for a root path."""
        row = self.db.fetchone(
            "SELECT * FROM scan_sessions WHERE root_path = ?", (root_path,)
        )
        return dict(row) if row else None

    def invalidate(self, root_path: str) -> None:
        """Invalidate (delete) cached scan for a path."""
        self.db.execute(
            "DELETE FROM scan_sessions WHERE root_path = ?", (root_path,)
        )
        self.db.commit()

    def invalidate_all(self) -> None:
        """Invalidate all cached scans."""
        self.db.execute("DELETE FROM scan_sessions")
        self.db.commit()
