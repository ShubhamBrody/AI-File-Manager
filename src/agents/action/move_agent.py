"""MoveAgent — Safely moves files and folders with logging."""

from __future__ import annotations

import os
import shutil
from typing import Any

from loguru import logger

from src.agents.base_agent import AgentResult, AgentTask, BaseAgent, PendingAction
from src.constants.agent_types import AgentMode, AgentType
from src.utils.file_utils import format_size, is_protected_path


class MoveAgent(BaseAgent):
    """Moves files/folders safely with pre-checks and undo logging."""

    name = "move"
    description = "Moves files and folders between locations with safety checks"
    agent_type = AgentType.MOVE
    mode = AgentMode.PERFORM
    requires_confirmation = True

    def execute(self, task: AgentTask) -> AgentResult:
        sources = task.target_paths
        destination = task.params.get("destination")

        if not sources:
            return self._error("No source paths provided")
        if not destination:
            return self._error("No destination path provided")

        # Safety checks
        for src in sources:
            if is_protected_path(src):
                return self._error(f"Cannot move protected path: {src}")

        # Validate destination exists or can be created
        if not os.path.exists(destination):
            try:
                os.makedirs(destination, exist_ok=True)
            except (OSError, PermissionError) as e:
                return self._error(f"Cannot create destination {destination}: {e}")

        # Build pending actions
        pending: list[PendingAction] = []
        total_size = 0

        for src in sources:
            if not os.path.exists(src):
                continue
            name = os.path.basename(src)
            dest_path = os.path.join(destination, name)

            # Check for naming conflicts
            if os.path.exists(dest_path):
                # Add counter suffix
                base, ext = os.path.splitext(name)
                counter = 1
                while os.path.exists(dest_path):
                    dest_path = os.path.join(destination, f"{base} ({counter}){ext}")
                    counter += 1

            size = 0
            if os.path.isfile(src):
                try:
                    size = os.path.getsize(src)
                except OSError:
                    pass
            total_size += size

            pending.append(PendingAction(
                action_type="move",
                target_path=src,
                description=f"Move: {src} → {dest_path}",
                details={"source": src, "destination": dest_path, "size": size},
                reversible=True,
                estimated_impact=format_size(size),
            ))

        if not pending:
            return self._success(message="No valid files to move.")

        if task.options.get("confirmed"):
            return self._execute_moves(pending)

        return self._needs_confirmation(
            pending,
            message=f"Will move {len(pending)} items ({format_size(total_size)}) to {destination}",
        )

    def _execute_moves(self, actions: list[PendingAction]) -> AgentResult:
        """Execute the move operations."""
        moved: list[dict[str, str]] = []
        errors: list[str] = []

        for action in actions:
            src = action.details["source"]
            dest = action.details["destination"]
            try:
                shutil.move(src, dest)
                moved.append({"source": src, "destination": dest})
                logger.info("Moved: {} → {}", src, dest)

                # Update file index if available
                if self.file_index:
                    self.file_index.delete_by_path(src)
            except (OSError, PermissionError, shutil.Error) as e:
                errors.append(f"{src}: {e}")
                logger.error("Move failed: {} → {} ({})", src, dest, e)

        result = AgentResult(
            success=len(errors) == 0,
            agent_name=self.name,
            data={"moved": moved, "errors": errors},
            message=f"Moved {len(moved)} items" + (f", {len(errors)} failed" if errors else ""),
            actions_taken=[m["source"] + " → " + m["destination"] for m in moved],
        )
        return result
