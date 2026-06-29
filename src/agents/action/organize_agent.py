"""OrganizeAgent — Coordinates multi-agent file organization workflows."""

from __future__ import annotations

import os
from typing import Any

from loguru import logger

from src.agents.base_agent import AgentResult, AgentTask, BaseAgent, PendingAction
from src.constants.agent_types import AgentMode, AgentType
from src.constants.file_categories import CATEGORY_DISPLAY, FileCategory
from src.utils.file_utils import format_size


class OrganizeAgent(BaseAgent):
    """Organizes files by category, coordinating with classifier and move agents.

    Strategies: by_type, by_date, by_size, custom
    """

    name = "organize"
    description = "Organizes files into structured folders by type, date, or custom rules"
    agent_type = AgentType.ORGANIZE
    mode = AgentMode.PERFORM
    requires_confirmation = True

    def execute(self, task: AgentTask) -> AgentResult:
        source = task.params.get("path") or (task.target_paths[0] if task.target_paths else None)
        if not source or not os.path.isdir(source):
            return self._error("Provide a valid source directory to organize")

        strategy = task.params.get("strategy", "by_type")
        destination = task.params.get("destination", source)

        if strategy == "by_type":
            return self._organize_by_type(source, destination, task)
        elif strategy == "by_size":
            return self._organize_by_size(source, destination, task)
        else:
            return self._organize_by_type(source, destination, task)

    def _organize_by_type(self, source: str, destination: str, task: AgentTask) -> AgentResult:
        """Organize files into category folders (Movies/, Music/, etc.)."""
        plan: list[PendingAction] = []
        total_size = 0
        category_counts: dict[str, int] = {}

        from src.constants.file_categories import EXTENSION_CATEGORY_MAP

        for item in os.listdir(source):
            item_path = os.path.join(source, item)
            if not os.path.isfile(item_path):
                continue

            ext = os.path.splitext(item)[1].lower()
            category = EXTENSION_CATEGORY_MAP.get(ext, FileCategory.UNKNOWN)

            if category == FileCategory.UNKNOWN:
                folder_name = "Other"
            else:
                display = CATEGORY_DISPLAY.get(category, {})
                folder_name = display.get("label", category.value.title())

            target_dir = os.path.join(destination, folder_name)
            target_path = os.path.join(target_dir, item)

            try:
                size = os.path.getsize(item_path)
            except OSError:
                size = 0

            total_size += size
            category_counts[folder_name] = category_counts.get(folder_name, 0) + 1

            plan.append(PendingAction(
                action_type="organize_move",
                target_path=item_path,
                description=f"Move {item} → {folder_name}/",
                details={
                    "source": item_path,
                    "destination": target_path,
                    "folder": target_dir,
                    "category": folder_name,
                    "size": size,
                },
                reversible=True,
                estimated_impact=format_size(size),
            ))

        if not plan:
            return self._success(message="No files to organize in this directory.")

        lines = [f"**Organization Plan** ({len(plan)} files, {format_size(total_size)})\n"]
        for folder, count in sorted(category_counts.items(), key=lambda x: -x[1]):
            lines.append(f"  - **{folder}**: {count} files")

        if task.options.get("confirmed"):
            return self._execute_organization(plan)

        return self._needs_confirmation(plan, message="\n".join(lines))

    def _organize_by_size(self, source: str, destination: str, task: AgentTask) -> AgentResult:
        """Organize files by size categories."""
        plan: list[PendingAction] = []

        for item in os.listdir(source):
            item_path = os.path.join(source, item)
            if not os.path.isfile(item_path):
                continue

            try:
                size = os.path.getsize(item_path)
            except OSError:
                continue

            if size > 1024 * 1024 * 1024:  # > 1GB
                folder_name = "Large (1GB+)"
            elif size > 100 * 1024 * 1024:  # > 100MB
                folder_name = "Medium (100MB-1GB)"
            elif size > 10 * 1024 * 1024:   # > 10MB
                folder_name = "Small (10MB-100MB)"
            else:
                folder_name = "Tiny (< 10MB)"

            target_dir = os.path.join(destination, folder_name)
            target_path = os.path.join(target_dir, item)

            plan.append(PendingAction(
                action_type="organize_move",
                target_path=item_path,
                description=f"Move {item} → {folder_name}/",
                details={
                    "source": item_path,
                    "destination": target_path,
                    "folder": target_dir,
                    "size": size,
                },
                reversible=True,
            ))

        if not plan:
            return self._success(message="No files to organize.")

        if task.options.get("confirmed"):
            return self._execute_organization(plan)

        return self._needs_confirmation(
            plan, message=f"Will organize {len(plan)} files by size into {destination}"
        )

    def _execute_organization(self, actions: list[PendingAction]) -> AgentResult:
        """Execute the organization plan — create folders and move files."""
        import shutil

        moved: list[str] = []
        errors: list[str] = []
        folders_created: set[str] = set()

        for action in actions:
            folder = action.details["folder"]
            src = action.details["source"]
            dest = action.details["destination"]

            try:
                if folder not in folders_created:
                    os.makedirs(folder, exist_ok=True)
                    folders_created.add(folder)

                shutil.move(src, dest)
                moved.append(src)
                logger.info("Organized: {} → {}", src, dest)
            except (OSError, PermissionError, shutil.Error) as e:
                errors.append(f"{src}: {e}")

        return AgentResult(
            success=len(errors) == 0,
            agent_name=self.name,
            data={"moved": len(moved), "errors": errors, "folders_created": list(folders_created)},
            message=f"Organized {len(moved)} files into {len(folders_created)} folders"
            + (f", {len(errors)} failed" if errors else ""),
            actions_taken=[f"Organized {len(moved)} files"],
        )
