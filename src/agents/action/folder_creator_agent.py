"""FolderCreatorAgent — Creates folder structures from templates or instructions."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from loguru import logger

from src.agents.base_agent import AgentResult, AgentTask, BaseAgent, PendingAction
from src.constants.agent_types import AgentMode, AgentType


# Built-in folder templates
FOLDER_TEMPLATES: dict[str, list[str]] = {
    "media_library": [
        "Movies", "TV Shows", "Music", "Podcasts", "Music Videos",
    ],
    "documents": [
        "Personal", "Work", "Finance", "Legal", "Education", "Receipts",
    ],
    "project": [
        "src", "docs", "tests", "assets", "build", "config",
    ],
    "downloads_organized": [
        "Software", "Documents", "Images", "Videos", "Music",
        "Archives", "Torrents", "Other",
    ],
    "gaming": [
        "Installed Games", "Game Saves", "Setup Files", "Mods", "Screenshots",
    ],
}


class FolderCreatorAgent(BaseAgent):
    """Creates folder structures — from templates or custom specifications."""

    name = "folder_creator"
    description = "Creates organized folder structures from templates or custom plans"
    agent_type = AgentType.FOLDER_CREATOR
    mode = AgentMode.PERFORM
    requires_confirmation = True

    def execute(self, task: AgentTask) -> AgentResult:
        base_path = task.params.get("path") or (task.target_paths[0] if task.target_paths else None)
        if not base_path:
            return self._error("No target path provided for folder creation")

        template = task.params.get("template")
        custom_folders = task.params.get("folders", [])

        if template and template in FOLDER_TEMPLATES:
            folders_to_create = FOLDER_TEMPLATES[template]
        elif custom_folders:
            folders_to_create = custom_folders
        else:
            return self._error(
                f"Specify a template ({', '.join(FOLDER_TEMPLATES.keys())}) or provide custom folder names"
            )

        # Build pending actions for confirmation
        pending: list[PendingAction] = []
        for folder_name in folders_to_create:
            full_path = os.path.join(base_path, folder_name)
            if not os.path.exists(full_path):
                pending.append(PendingAction(
                    action_type="create_folder",
                    target_path=full_path,
                    description=f"Create folder: {full_path}",
                    reversible=True,
                ))

        if not pending:
            return self._success(message="All folders already exist — nothing to create.")

        # If task options say "confirmed", execute immediately
        if task.options.get("confirmed"):
            return self._execute_creation(pending)

        return self._needs_confirmation(
            pending,
            message=f"Will create {len(pending)} folders in {base_path}",
        )

    def _execute_creation(self, actions: list[PendingAction]) -> AgentResult:
        """Actually create the folders."""
        created: list[str] = []
        errors: list[str] = []

        for action in actions:
            try:
                os.makedirs(action.target_path, exist_ok=True)
                created.append(action.target_path)
            except (OSError, PermissionError) as e:
                errors.append(f"{action.target_path}: {e}")

        if errors:
            return self._error(
                f"Created {len(created)} folders, {len(errors)} failed",
                data={"created": created, "errors": errors},
            )

        return self._success(
            data={"created": created},
            message=f"Successfully created {len(created)} folders",
        )
