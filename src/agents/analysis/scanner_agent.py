"""ScannerAgent — Parallel directory scanning across drives."""

from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any

from loguru import logger

from src.agents.base_agent import AgentResult, AgentTask, BaseAgent
from src.constants.agent_types import AgentMode, AgentType
from src.constants.file_categories import EXTENSION_CATEGORY_MAP, FileCategory
from src.utils.config import get


class ScannerAgent(BaseAgent):
    """Scans drives/directories in parallel using ThreadPoolExecutor.

    Collects file metadata and batch-inserts into the file_index table.
    """

    name = "scanner"
    description = "Scans drives and directories to index all files"
    agent_type = AgentType.SCANNER
    mode = AgentMode.ASK

    def execute(self, task: AgentTask) -> AgentResult:
        target_paths = task.target_paths
        if not target_paths:
            # Default: scan all drives
            from src.utils.drive_utils import discover_drives
            drives = discover_drives()
            target_paths = [d.letter for d in drives]

        logger.info("ScannerAgent: scanning {} paths", len(target_paths))

        excluded = set(get("scanning.excluded_dirs", []) or [])
        max_depth = get("scanning.max_depth", 50)
        batch_size = get("threading.scan_batch_size", 500)

        total_files = 0
        total_size = 0
        errors: list[str] = []

        for root_path in target_paths:
            if self.scan_cache and self.scan_cache.is_scan_fresh(root_path):
                logger.info("Scan cache fresh for {}, skipping", root_path)
                continue

            count, size, errs = self._scan_directory(
                root_path, excluded, max_depth, batch_size
            )
            total_files += count
            total_size += size
            errors.extend(errs)

            if self.scan_cache:
                self.scan_cache.finish_scan(root_path, count, size)

        from src.utils.file_utils import format_size

        message = f"Scanned {total_files:,} files ({format_size(total_size)}) across {len(target_paths)} location(s)"
        if errors:
            message += f" with {len(errors)} access errors"

        return self._success(
            data={
                "total_files": total_files,
                "total_size": total_size,
                "paths_scanned": target_paths,
                "error_count": len(errors),
            },
            message=message,
        )

    def _scan_directory(
        self,
        root_path: str,
        excluded: set[str],
        max_depth: int,
        batch_size: int,
    ) -> tuple[int, int, list[str]]:
        """Scan a single directory tree. Returns (file_count, total_size, errors)."""
        if self.scan_cache:
            self.scan_cache.start_scan(root_path)

        batch: list[dict[str, Any]] = []
        file_count = 0
        total_size = 0
        errors: list[str] = []
        root_depth = root_path.count(os.sep)

        for dirpath, dirnames, filenames in os.walk(root_path, topdown=True):
            # Depth check
            current_depth = dirpath.count(os.sep) - root_depth
            if current_depth >= max_depth:
                dirnames.clear()
                continue

            # Prune excluded directories
            dirnames[:] = [
                d for d in dirnames
                if d not in excluded and not d.startswith("$")
            ]

            for fname in filenames:
                filepath = os.path.join(dirpath, fname)
                try:
                    st = os.stat(filepath)
                    ext = os.path.splitext(fname)[1].lower()
                    cat = EXTENSION_CATEGORY_MAP.get(ext, FileCategory.UNKNOWN)

                    drive = os.path.splitdrive(filepath)[0] + "\\"

                    batch.append({
                        "path": filepath,
                        "name": fname,
                        "extension": ext,
                        "size": st.st_size,
                        "category": cat.value,
                        "modified_at": st.st_mtime,
                        "accessed_at": st.st_atime,
                        "created_at": getattr(st, "st_birthtime", st.st_ctime),
                        "is_hidden": 0,
                        "drive": drive,
                        "parent_dir": dirpath,
                    })
                    file_count += 1
                    total_size += st.st_size

                    # Flush batch
                    if len(batch) >= batch_size:
                        if self.file_index:
                            self.file_index.upsert_batch(batch)
                        batch.clear()

                except (OSError, PermissionError) as e:
                    errors.append(f"{filepath}: {e}")
                    continue

        # Flush remaining
        if batch and self.file_index:
            self.file_index.upsert_batch(batch)

        logger.info("Scanned {}: {} files, {} bytes", root_path, file_count, total_size)
        return file_count, total_size, errors
