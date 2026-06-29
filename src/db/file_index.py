"""File metadata index — CRUD operations on the file_index table."""

from __future__ import annotations

import time
from typing import Any

from loguru import logger

from src.db.database import Database


class FileIndex:
    """CRUD for the file_index table."""

    def __init__(self, db: Database):
        self.db = db

    # ── Insert / Update ──────────────────────────────────────────

    def upsert_file(self, file_data: dict[str, Any]) -> None:
        """Insert or update a single file record."""
        self.db.execute(
            """INSERT OR REPLACE INTO file_index
               (path, name, extension, size, category, modified_at, accessed_at,
                created_at, file_hash, is_hidden, drive, parent_dir, scanned_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                file_data["path"],
                file_data["name"],
                file_data.get("extension", ""),
                file_data.get("size", 0),
                file_data.get("category", "unknown"),
                file_data.get("modified_at"),
                file_data.get("accessed_at"),
                file_data.get("created_at"),
                file_data.get("file_hash"),
                file_data.get("is_hidden", 0),
                file_data.get("drive", ""),
                file_data.get("parent_dir", ""),
                time.time(),
            ),
        )

    def upsert_batch(self, files: list[dict[str, Any]]) -> int:
        """Insert or update a batch of file records. Returns count inserted."""
        if not files:
            return 0
        params = [
            (
                f["path"],
                f["name"],
                f.get("extension", ""),
                f.get("size", 0),
                f.get("category", "unknown"),
                f.get("modified_at"),
                f.get("accessed_at"),
                f.get("created_at"),
                f.get("file_hash"),
                f.get("is_hidden", 0),
                f.get("drive", ""),
                f.get("parent_dir", ""),
                time.time(),
            )
            for f in files
        ]
        self.db.executemany(
            """INSERT OR REPLACE INTO file_index
               (path, name, extension, size, category, modified_at, accessed_at,
                created_at, file_hash, is_hidden, drive, parent_dir, scanned_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            params,
        )
        self.db.commit()
        return len(params)

    # ── Queries ──────────────────────────────────────────────────

    def count_by_category(self, category: str | None = None, drive: str | None = None) -> int | dict[str, int]:
        """Count files, optionally filtered by category and/or drive.

        If category is None, returns a dict of {category: count} for all categories.
        """
        conditions: list[str] = []
        params: list[str] = []

        if drive:
            conditions.append("drive = ?")
            params.append(drive)

        if category:
            conditions.append("category = ?")
            params.append(category)
            where = f" WHERE {' AND '.join(conditions)}" if conditions else ""
            row = self.db.fetchone(f"SELECT COUNT(*) as cnt FROM file_index{where}", tuple(params))
            return row["cnt"] if row else 0

        # All categories
        where = f" WHERE {' AND '.join(conditions)}" if conditions else ""
        rows = self.db.fetchall(
            f"SELECT category, COUNT(*) as cnt FROM file_index{where} GROUP BY category",
            tuple(params),
        )
        return {r["category"]: r["cnt"] for r in rows}

    def total_size_by_category(self, category: str | None = None, drive: str | None = None) -> int | dict[str, int]:
        """Sum file sizes, optionally filtered by category and/or drive."""
        conditions: list[str] = []
        params: list[str] = []

        if drive:
            conditions.append("drive = ?")
            params.append(drive)

        if category:
            conditions.append("category = ?")
            params.append(category)
            where = f" WHERE {' AND '.join(conditions)}" if conditions else ""
            row = self.db.fetchone(f"SELECT COALESCE(SUM(size), 0) as total FROM file_index{where}", tuple(params))
            return row["total"] if row else 0

        where = f" WHERE {' AND '.join(conditions)}" if conditions else ""
        rows = self.db.fetchall(
            f"SELECT category, COALESCE(SUM(size), 0) as total FROM file_index{where} GROUP BY category",
            tuple(params),
        )
        return {r["category"]: r["total"] for r in rows}

    def get_largest_files(
        self, limit: int = 20, category: str | None = None, drive: str | None = None,
    ) -> list[dict[str, Any]]:
        """Get the N largest files, optionally filtered by category and/or drive."""
        conditions: list[str] = []
        params: list[Any] = []

        if category:
            conditions.append("category = ?")
            params.append(category)
        if drive:
            conditions.append("drive = ?")
            params.append(drive)

        where = f" WHERE {' AND '.join(conditions)}" if conditions else ""
        params.append(limit)
        rows = self.db.fetchall(
            f"SELECT * FROM file_index{where} ORDER BY size DESC LIMIT ?",
            tuple(params),
        )
        return [dict(r) for r in rows]

    def get_idle_files(self, days: int = 180, limit: int = 100) -> list[dict[str, Any]]:
        """Get files not accessed in the last N days."""
        cutoff = time.time() - (days * 86400)
        rows = self.db.fetchall(
            """SELECT * FROM file_index
               WHERE accessed_at IS NOT NULL AND accessed_at < ?
               ORDER BY size DESC LIMIT ?""",
            (cutoff, limit),
        )
        return [dict(r) for r in rows]

    def get_files_by_size_group(self) -> list[tuple[int, list[str]]]:
        """Group files by size for duplicate detection.

        Returns list of (size, [path1, path2, ...]) where size has 2+ files.
        """
        rows = self.db.fetchall(
            """SELECT size, GROUP_CONCAT(path, '|||') as paths
               FROM file_index
               WHERE size > 0
               GROUP BY size
               HAVING COUNT(*) >= 2
               ORDER BY size DESC""",
        )
        return [(r["size"], r["paths"].split("|||")) for r in rows]

    def search_files(
        self,
        name_pattern: str | None = None,
        category: str | None = None,
        extension: str | None = None,
        min_size: int | None = None,
        max_size: int | None = None,
        drive: str | None = None,
        path_pattern: str | None = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        """Flexible file search with multiple optional filters."""
        conditions: list[str] = []
        params: list[Any] = []

        if name_pattern:
            conditions.append("name LIKE ?")
            params.append(f"%{name_pattern}%")
        if category:
            conditions.append("category = ?")
            params.append(category)
        if extension:
            conditions.append("extension = ?")
            params.append(extension if extension.startswith(".") else f".{extension}")
        if min_size is not None:
            conditions.append("size >= ?")
            params.append(min_size)
        if max_size is not None:
            conditions.append("size <= ?")
            params.append(max_size)
        if drive:
            conditions.append("drive = ?")
            params.append(drive)
        if path_pattern:
            conditions.append("path LIKE ?")
            params.append(f"%{path_pattern}%")

        where = f" WHERE {' AND '.join(conditions)}" if conditions else ""
        params.append(limit)
        rows = self.db.fetchall(
            f"SELECT * FROM file_index{where} ORDER BY size DESC LIMIT ?",
            tuple(params),
        )
        return [dict(r) for r in rows]

    def get_total_stats(self, drive: str | None = None) -> dict[str, Any]:
        """Get overall statistics."""
        if drive:
            row = self.db.fetchone(
                "SELECT COUNT(*) as count, COALESCE(SUM(size), 0) as total_size FROM file_index WHERE drive = ?",
                (drive,),
            )
        else:
            row = self.db.fetchone(
                "SELECT COUNT(*) as count, COALESCE(SUM(size), 0) as total_size FROM file_index",
            )
        if row:
            return {"file_count": row["count"], "total_size": row["total_size"]}
        return {"file_count": 0, "total_size": 0}

    def delete_by_path(self, path: str) -> None:
        """Remove a file record from the index."""
        self.db.execute("DELETE FROM file_index WHERE path = ?", (path,))
        self.db.commit()

    def get_largest_directories(
        self, drive: str | None = None, depth: int = 1, limit: int = 15,
    ) -> list[dict[str, Any]]:
        """Get directories consuming the most space.

        Args:
            drive: Filter to a specific drive (e.g. "C:\\").
            depth: Folder depth from drive root (1 = top-level folders).
            limit: Max results.

        Returns list of {"directory": ..., "size": ..., "file_count": ...}.
        """
        conditions: list[str] = []
        params: list[Any] = []

        if drive:
            conditions.append("drive = ?")
            params.append(drive)

        where = f" WHERE {' AND '.join(conditions)}" if conditions else ""
        params.append(limit)

        # Use parent_dir to group; for depth=1 extract top-level folder
        if depth == 1 and drive:
            # Extract first path component after drive letter
            # e.g. C:\Users\...\file.txt → C:\Users
            drive_prefix = drive.rstrip("\\")
            rows = self.db.fetchall(
                f"""SELECT
                      SUBSTR(parent_dir, 1, INSTR(SUBSTR(parent_dir, {len(drive_prefix) + 2}), '\\') + {len(drive_prefix)}) as directory,
                      SUM(size) as total_size,
                      COUNT(*) as file_count
                    FROM file_index
                    {where}
                    GROUP BY directory
                    HAVING directory != '' AND directory != ?
                    ORDER BY total_size DESC
                    LIMIT ?""",
                tuple(params[:-1]) + (drive_prefix, limit),
            )
        else:
            rows = self.db.fetchall(
                f"""SELECT parent_dir as directory, SUM(size) as total_size, COUNT(*) as file_count
                    FROM file_index{where}
                    GROUP BY parent_dir
                    ORDER BY total_size DESC
                    LIMIT ?""",
                tuple(params),
            )

        return [
            {"directory": r["directory"], "size": r["total_size"], "file_count": r["file_count"]}
            for r in rows
            if r["directory"]
        ]

    def get_top_extensions(
        self, drive: str | None = None, limit: int = 15,
    ) -> list[dict[str, Any]]:
        """Get file extensions consuming the most space.

        Returns list of {"extension": ..., "size": ..., "file_count": ...}.
        """
        conditions: list[str] = []
        params: list[Any] = []

        if drive:
            conditions.append("drive = ?")
            params.append(drive)

        # Only non-empty extensions
        conditions.append("extension != ''")
        where = f" WHERE {' AND '.join(conditions)}" if conditions else ""
        params.append(limit)

        rows = self.db.fetchall(
            f"""SELECT extension, SUM(size) as total_size, COUNT(*) as file_count
                FROM file_index{where}
                GROUP BY extension
                ORDER BY total_size DESC
                LIMIT ?""",
            tuple(params),
        )
        return [
            {"extension": r["extension"], "size": r["total_size"], "file_count": r["file_count"]}
            for r in rows
        ]

    def delete_by_directory(self, directory: str) -> int:
        """Remove all file records under a directory. Returns count deleted."""
        # Ensure trailing separator for prefix match
        prefix = directory.rstrip("\\").rstrip("/") + "\\"
        cursor = self.db.execute(
            "DELETE FROM file_index WHERE path LIKE ?",
            (f"{prefix}%",),
        )
        self.db.commit()
        return cursor.rowcount
