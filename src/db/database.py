"""SQLite database connection, schema initialization, and helpers."""

from __future__ import annotations

import sqlite3
import threading
from pathlib import Path

from loguru import logger

from src.utils.config import get, get_data_dir

_SCHEMA_VERSION = 1

_SCHEMA_SQL = """
-- File index: core table holding every scanned file's metadata
CREATE TABLE IF NOT EXISTS file_index (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    path        TEXT    UNIQUE NOT NULL,
    name        TEXT    NOT NULL,
    extension   TEXT,
    size        INTEGER NOT NULL DEFAULT 0,
    category    TEXT    NOT NULL DEFAULT 'unknown',
    modified_at REAL,
    accessed_at REAL,
    created_at  REAL,
    file_hash   TEXT,
    is_hidden   INTEGER NOT NULL DEFAULT 0,
    drive       TEXT,
    parent_dir  TEXT,
    scanned_at  REAL    NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_file_path       ON file_index(path);
CREATE INDEX IF NOT EXISTS idx_file_category   ON file_index(category);
CREATE INDEX IF NOT EXISTS idx_file_extension  ON file_index(extension);
CREATE INDEX IF NOT EXISTS idx_file_size       ON file_index(size);
CREATE INDEX IF NOT EXISTS idx_file_drive      ON file_index(drive);
CREATE INDEX IF NOT EXISTS idx_file_parent     ON file_index(parent_dir);
CREATE INDEX IF NOT EXISTS idx_file_accessed   ON file_index(accessed_at);

-- Scan sessions: tracks when each directory was last scanned
CREATE TABLE IF NOT EXISTS scan_sessions (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    root_path  TEXT    UNIQUE NOT NULL,
    started_at REAL    NOT NULL,
    finished_at REAL,
    file_count INTEGER DEFAULT 0,
    total_size INTEGER DEFAULT 0,
    status     TEXT    DEFAULT 'running'
);

-- Conversations: chat history
CREATE TABLE IF NOT EXISTS conversations (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at REAL    NOT NULL,
    title      TEXT
);

-- Messages: individual chat messages
CREATE TABLE IF NOT EXISTS messages (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id INTEGER NOT NULL,
    role            TEXT    NOT NULL,
    content         TEXT    NOT NULL,
    timestamp       REAL    NOT NULL,
    metadata        TEXT,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_msg_conv ON messages(conversation_id);

-- Schema version tracking
CREATE TABLE IF NOT EXISTS schema_meta (
    key   TEXT PRIMARY KEY,
    value TEXT
);
"""


class Database:
    """Thread-safe SQLite database manager.

    Uses one connection per thread via threading.local().
    """

    def __init__(self, db_path: str | Path | None = None):
        if db_path is None:
            data_dir = get_data_dir()
            db_name = Path(get("database.path", "data/file_manager.db")).name
            db_path = data_dir / db_name

        self.db_path = str(db_path)
        self._local = threading.local()
        self._init_schema()
        logger.info("Database initialized at {}", self.db_path)

    def _get_connection(self) -> sqlite3.Connection:
        """Get a thread-local connection."""
        conn = getattr(self._local, "conn", None)
        if conn is None:
            conn = sqlite3.connect(self.db_path, timeout=30)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA foreign_keys=ON")
            conn.execute("PRAGMA synchronous=NORMAL")
            self._local.conn = conn
        return conn

    def _init_schema(self) -> None:
        """Create tables if they don't exist."""
        conn = self._get_connection()
        conn.executescript(_SCHEMA_SQL)
        conn.execute(
            "INSERT OR REPLACE INTO schema_meta (key, value) VALUES (?, ?)",
            ("version", str(_SCHEMA_VERSION)),
        )
        conn.commit()

    def execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        """Execute a single SQL statement."""
        conn = self._get_connection()
        return conn.execute(sql, params)

    def executemany(self, sql: str, params_list: list[tuple]) -> sqlite3.Cursor:
        """Execute a SQL statement for each set of params."""
        conn = self._get_connection()
        return conn.executemany(sql, params_list)

    def commit(self) -> None:
        """Commit the current transaction."""
        self._get_connection().commit()

    def fetchone(self, sql: str, params: tuple = ()) -> sqlite3.Row | None:
        """Execute and fetch one row."""
        return self.execute(sql, params).fetchone()

    def fetchall(self, sql: str, params: tuple = ()) -> list[sqlite3.Row]:
        """Execute and fetch all rows."""
        return self.execute(sql, params).fetchall()

    def close(self) -> None:
        """Close the thread-local connection."""
        conn = getattr(self._local, "conn", None)
        if conn:
            conn.close()
            self._local.conn = None
