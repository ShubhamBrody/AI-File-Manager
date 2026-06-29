"""DeleteAgent — Safe file deletion via send2trash (Recycle Bin)."""

from __future__ import annotations

import os
from typing import Any

from loguru import logger
from send2trash import send2trash

from src.agents.base_agent import AgentResult, AgentTask, BaseAgent, PendingAction
from src.constants.agent_types import AgentMode, AgentType
from src.utils.config import get
from src.utils.file_utils import format_size, is_protected_path


class DeleteAgent(BaseAgent):
    """Deletes files/folders safely, sending them to the Recycle Bin by default."""

    name = "delete"
    description = "Deletes files and folders (sends to Recycle Bin by default)"
    agent_type = AgentType.DELETE
    mode = AgentMode.PERFORM
    requires_confirmation = True

    def execute(self, task: AgentTask) -> AgentResult:
        paths = task.target_paths
        if not paths:
            return self._error("No paths provided for deletion")

        # Safety: filter out protected paths
        blocked: list[str] = []
        valid: list[str] = []
        for p in paths:
            if is_protected_path(p):
                blocked.append(p)
            elif os.path.exists(p):
                valid.append(p)

        if blocked:
            logger.warning("Blocked deletion of protected paths: {}", blocked)

        if not valid:
            msg = "No valid paths to delete"
            if blocked:
                msg += f" ({len(blocked)} protected paths were blocked)"
            return self._error(msg)

        # Calculate total size
        total_size = 0
        pending: list[PendingAction] = []

        for p in valid:
            try:
                if os.path.isfile(p):
                    size = os.path.getsize(p)
                else:
                    size = self._get_dir_size(p)
                total_size += size
            except OSError:
                size = 0

            pending.append(PendingAction(
                action_type="delete",
                target_path=p,
                description=f"Delete: {p} ({format_size(size)})",
                details={"size": size},
                reversible=True,  # Recycle Bin is reversible
                estimated_impact=f"Frees {format_size(size)}",
            ))

        # Check size limit warning
        max_gb = get("safety.max_delete_size_gb", 50)
        if total_size > max_gb * 1024 * 1024 * 1024:
            logger.warning("Large deletion requested: {}", format_size(total_size))

        if task.options.get("confirmed"):
            return self._execute_delete(pending)

        msg = f"Will delete {len(pending)} items, freeing **{format_size(total_size)}**"
        if blocked:
            msg += f"\n({len(blocked)} protected paths were excluded)"
        return self._needs_confirmation(pending, message=msg)

    def _execute_delete(self, actions: list[PendingAction]) -> AgentResult:
        """Execute deletions via send2trash."""
        deleted: list[str] = []
        freed = 0
        errors: list[str] = []

        for action in actions:
            path = action.target_path
            try:
                send2trash(path)
                deleted.append(path)
                freed += action.details.get("size", 0)
                logger.info("Deleted (to trash): {}", path)

                # Remove from file index
                if self.file_index:
                    if os.path.sep in path:
                        self.file_index.delete_by_path(path)
            except Exception as e:
                errors.append(f"{path}: {e}")
                logger.error("Delete failed: {} ({})", path, e)

        return AgentResult(
            success=len(errors) == 0,
            agent_name=self.name,
            data={"deleted": deleted, "freed": freed, "errors": errors},
            message=f"Deleted {len(deleted)} items, freed {format_size(freed)}"
            + (f", {len(errors)} failed" if errors else ""),
            actions_taken=[f"Deleted: {p}" for p in deleted],
        )

    def _get_dir_size(self, dirpath: str) -> int:
        """Calculate directory size."""
        total = 0
        for root, _dirs, files in os.walk(dirpath):
            for f in files:
                try:
                    total += os.path.getsize(os.path.join(root, f))
                except OSError:
                    continue
        return total
