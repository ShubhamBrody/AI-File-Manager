"""RenameAgent — Renames files and folders, supports batch patterns."""

from __future__ import annotations

import os
import re
from typing import Any

from loguru import logger

from src.agents.base_agent import AgentResult, AgentTask, BaseAgent, PendingAction
from src.constants.agent_types import AgentMode, AgentType
from src.utils.file_utils import is_protected_path


class RenameAgent(BaseAgent):
    """Renames files and folders — single or batch with patterns."""

    name = "rename"
    description = "Renames files and folders, supports batch renaming with patterns"
    agent_type = AgentType.RENAME
    mode = AgentMode.PERFORM
    requires_confirmation = True

    def execute(self, task: AgentTask) -> AgentResult:
        paths = task.target_paths
        new_name = task.params.get("new_name")
        pattern = task.params.get("pattern")  # e.g., "sequential", "date_prefix"

        if not paths:
            return self._error("No paths provided for renaming")

        pending: list[PendingAction] = []

        if len(paths) == 1 and new_name:
            # Single rename
            return self._plan_single_rename(paths[0], new_name, task)
        elif pattern:
            # Batch rename with pattern
            return self._plan_batch_rename(paths, pattern, task)
        else:
            return self._error("Provide a new_name for single rename or a pattern for batch rename")

    def _plan_single_rename(self, path: str, new_name: str, task: AgentTask) -> AgentResult:
        """Plan a single file/folder rename."""
        if is_protected_path(path):
            return self._error(f"Cannot rename protected path: {path}")
        if not os.path.exists(path):
            return self._error(f"Path does not exist: {path}")

        parent = os.path.dirname(path)
        new_path = os.path.join(parent, new_name)

        if os.path.exists(new_path):
            return self._error(f"Target already exists: {new_path}")

        pending = [PendingAction(
            action_type="rename",
            target_path=path,
            description=f"Rename: {os.path.basename(path)} → {new_name}",
            details={"old_path": path, "new_path": new_path},
            reversible=True,
        )]

        if task.options.get("confirmed"):
            return self._execute_renames(pending)

        return self._needs_confirmation(pending, message=f"Rename {os.path.basename(path)} → {new_name}")

    def _plan_batch_rename(self, paths: list[str], pattern: str, task: AgentTask) -> AgentResult:
        """Plan batch renames using a pattern."""
        pending: list[PendingAction] = []

        for idx, path in enumerate(sorted(paths)):
            if not os.path.exists(path) or is_protected_path(path):
                continue

            parent = os.path.dirname(path)
            _name, ext = os.path.splitext(os.path.basename(path))

            if pattern == "sequential":
                prefix = task.params.get("prefix", "File")
                new_name = f"{prefix}_{idx + 1:04d}{ext}"
            elif pattern == "lowercase":
                new_name = os.path.basename(path).lower()
            elif pattern == "replace_spaces":
                new_name = os.path.basename(path).replace(" ", "_")
            else:
                continue

            new_path = os.path.join(parent, new_name)
            if os.path.exists(new_path) and new_path != path:
                continue  # Skip conflicts

            pending.append(PendingAction(
                action_type="rename",
                target_path=path,
                description=f"Rename: {os.path.basename(path)} → {new_name}",
                details={"old_path": path, "new_path": new_path},
                reversible=True,
            ))

        if not pending:
            return self._success(message="No files to rename (all skipped due to conflicts or invalid paths)")

        if task.options.get("confirmed"):
            return self._execute_renames(pending)

        return self._needs_confirmation(
            pending,
            message=f"Will rename {len(pending)} files using '{pattern}' pattern",
        )

    def _execute_renames(self, actions: list[PendingAction]) -> AgentResult:
        """Execute rename operations."""
        renamed: list[dict[str, str]] = []
        errors: list[str] = []

        for action in actions:
            old_path = action.details["old_path"]
            new_path = action.details["new_path"]
            try:
                os.rename(old_path, new_path)
                renamed.append({"old": old_path, "new": new_path})
                logger.info("Renamed: {} → {}", old_path, new_path)

                if self.file_index:
                    self.file_index.delete_by_path(old_path)
            except (OSError, PermissionError) as e:
                errors.append(f"{old_path}: {e}")

        return AgentResult(
            success=len(errors) == 0,
            agent_name=self.name,
            data={"renamed": renamed, "errors": errors},
            message=f"Renamed {len(renamed)} items" + (f", {len(errors)} failed" if errors else ""),
            actions_taken=[f"{r['old']} → {r['new']}" for r in renamed],
        )
