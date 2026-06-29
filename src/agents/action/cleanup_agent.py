"""CleanupAgent — Identifies and removes temp files, caches, and junk."""

from __future__ import annotations

import os
import tempfile
from typing import Any

from loguru import logger

from src.agents.base_agent import AgentResult, AgentTask, BaseAgent, PendingAction
from src.constants.agent_types import AgentMode, AgentType
from src.constants.file_categories import JUNK_DIRECTORIES, JUNK_FILENAMES
from src.utils.file_utils import format_size


# Well-known cleanup locations on Windows
CLEANUP_LOCATIONS: list[dict[str, str]] = [
    {"name": "Windows Temp", "path": tempfile.gettempdir()},
    {"name": "User Temp", "path": os.path.join(os.path.expanduser("~"), "AppData", "Local", "Temp")},
    {"name": "Prefetch", "path": r"C:\Windows\Prefetch"},
    {"name": "Recent", "path": os.path.join(os.path.expanduser("~"), "AppData", "Roaming", "Microsoft", "Windows", "Recent")},
]


class CleanupAgent(BaseAgent):
    """Scans for and removes temporary files, caches, and other junk."""

    name = "cleanup"
    description = "Finds and removes temporary files, browser caches, and system junk"
    agent_type = AgentType.CLEANUP
    mode = AgentMode.PERFORM
    requires_confirmation = True

    def execute(self, task: AgentTask) -> AgentResult:
        scan_paths = task.target_paths
        include_system = task.params.get("include_system_temp", False)

        junk_found: list[dict[str, Any]] = []
        total_size = 0

        # Scan user-specified paths for junk files/dirs
        if scan_paths:
            for path in scan_paths:
                found, size = self._scan_for_junk(path)
                junk_found.extend(found)
                total_size += size

        # Scan well-known cleanup locations
        if include_system:
            for loc in CLEANUP_LOCATIONS:
                if os.path.exists(loc["path"]):
                    found, size = self._scan_temp_directory(loc["path"], loc["name"])
                    junk_found.extend(found)
                    total_size += size

        if not junk_found:
            return self._success(
                data={"items": [], "total_size": 0},
                message="No junk files found. Your system looks clean!",
            )

        # Group by type
        by_type: dict[str, list[dict[str, Any]]] = {}
        for item in junk_found:
            t = item.get("junk_type", "other")
            by_type.setdefault(t, []).append(item)

        pending: list[PendingAction] = []
        for item in junk_found:
            pending.append(PendingAction(
                action_type="cleanup_delete",
                target_path=item["path"],
                description=f"Delete: {item['name']} ({format_size(item['size'])})",
                details=item,
                reversible=False,  # Temp files — not worth recycling
                estimated_impact=format_size(item["size"]),
            ))

        lines = [
            f"**Found {len(junk_found)} junk items** — {format_size(total_size)} reclaimable\n",
        ]
        for junk_type, items in sorted(by_type.items(), key=lambda x: -sum(i["size"] for i in x[1])):
            type_size = sum(i["size"] for i in items)
            lines.append(f"  **{junk_type}**: {len(items)} items, {format_size(type_size)}")

        if task.options.get("confirmed"):
            return self._execute_cleanup(pending)

        return self._needs_confirmation(pending, message="\n".join(lines))

    def _scan_for_junk(self, root_path: str) -> tuple[list[dict[str, Any]], int]:
        """Scan a directory for junk files and directories."""
        junk: list[dict[str, Any]] = []
        total_size = 0

        try:
            for dirpath, dirnames, filenames in os.walk(root_path, topdown=True):
                # Check for junk directories
                junk_dirs = [d for d in dirnames if d.lower() in JUNK_DIRECTORIES]
                for d in junk_dirs:
                    full_path = os.path.join(dirpath, d)
                    try:
                        size = sum(
                            os.path.getsize(os.path.join(r, f))
                            for r, _, files in os.walk(full_path)
                            for f in files
                        )
                    except (OSError, PermissionError):
                        size = 0
                    if size > 0:
                        junk.append({
                            "path": full_path,
                            "name": d,
                            "size": size,
                            "junk_type": "cache_directory",
                            "is_dir": True,
                        })
                        total_size += size

                # Don't recurse into junk dirs we already counted
                dirnames[:] = [d for d in dirnames if d.lower() not in JUNK_DIRECTORIES]

                # Check for junk files
                for fname in filenames:
                    if fname.lower() in JUNK_FILENAMES:
                        full_path = os.path.join(dirpath, fname)
                        try:
                            size = os.path.getsize(full_path)
                        except OSError:
                            size = 0
                        junk.append({
                            "path": full_path,
                            "name": fname,
                            "size": size,
                            "junk_type": "junk_file",
                            "is_dir": False,
                        })
                        total_size += size

                    # Check for temp file extensions
                    ext = os.path.splitext(fname)[1].lower()
                    if ext in {".tmp", ".bak", ".old", ".cache", ".swp", ".crdownload", ".part"}:
                        full_path = os.path.join(dirpath, fname)
                        try:
                            size = os.path.getsize(full_path)
                        except OSError:
                            size = 0
                        junk.append({
                            "path": full_path,
                            "name": fname,
                            "size": size,
                            "junk_type": "temp_file",
                            "is_dir": False,
                        })
                        total_size += size
        except (PermissionError, OSError):
            pass

        return junk, total_size

    def _scan_temp_directory(self, path: str, name: str) -> tuple[list[dict[str, Any]], int]:
        """Scan a system temp directory."""
        junk: list[dict[str, Any]] = []
        total_size = 0

        try:
            for item in os.listdir(path):
                full_path = os.path.join(path, item)
                try:
                    if os.path.isfile(full_path):
                        size = os.path.getsize(full_path)
                    elif os.path.isdir(full_path):
                        size = sum(
                            os.path.getsize(os.path.join(r, f))
                            for r, _, files in os.walk(full_path)
                            for f in files
                        )
                    else:
                        continue
                except (OSError, PermissionError):
                    continue

                junk.append({
                    "path": full_path,
                    "name": item,
                    "size": size,
                    "junk_type": f"system_temp ({name})",
                    "is_dir": os.path.isdir(full_path),
                })
                total_size += size
        except (PermissionError, OSError):
            pass

        return junk, total_size

    def _execute_cleanup(self, actions: list[PendingAction]) -> AgentResult:
        """Execute cleanup deletions."""
        import shutil

        deleted: list[str] = []
        freed = 0
        errors: list[str] = []

        for action in actions:
            path = action.target_path
            try:
                if action.details.get("is_dir"):
                    shutil.rmtree(path, ignore_errors=True)
                else:
                    os.remove(path)
                deleted.append(path)
                freed += action.details.get("size", 0)
            except (OSError, PermissionError) as e:
                errors.append(f"{path}: {e}")

        return AgentResult(
            success=True,
            agent_name=self.name,
            data={"deleted": len(deleted), "freed": freed, "errors": errors},
            message=f"Cleaned up {len(deleted)} items, freed {format_size(freed)}",
            actions_taken=[f"Cleaned {len(deleted)} junk items"],
        )
