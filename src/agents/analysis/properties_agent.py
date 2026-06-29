"""PropertiesAgent — Returns detailed metadata for files and folders."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from src.agents.base_agent import AgentResult, AgentTask, BaseAgent
from src.constants.agent_types import AgentMode, AgentType
from src.utils.file_utils import format_size, get_file_info, get_folder_info, get_folder_size_recursive


class PropertiesAgent(BaseAgent):
    """Retrieves detailed properties of files and folders."""

    name = "properties"
    description = "Gets detailed properties and metadata for files and folders"
    agent_type = AgentType.PROPERTIES
    mode = AgentMode.ASK

    def execute(self, task: AgentTask) -> AgentResult:
        paths = task.target_paths
        if not paths:
            return self._error("No path provided")

        results: list[dict[str, Any]] = []

        for target in paths:
            p = Path(target)
            if p.is_file():
                info = get_file_info(target)
                if info:
                    results.append(info)
            elif p.is_dir():
                info = get_folder_info(target)
                if info:
                    # Add recursive size if requested
                    if task.options.get("include_size", True):
                        total_size = get_folder_size_recursive(target)
                        info["total_size"] = total_size
                        info["total_size_formatted"] = format_size(total_size)
                    results.append(info)
            else:
                results.append({"path": target, "error": "Path does not exist"})

        if len(results) == 1:
            return self._success(data=results[0], message=self._format_single(results[0]))
        return self._success(data=results, message=f"Retrieved properties for {len(results)} items")

    def _format_single(self, info: dict[str, Any]) -> str:
        """Format a single file/folder's properties as a readable string."""
        lines: list[str] = []
        lines.append(f"**{info.get('name', 'Unknown')}**")
        lines.append(f"Path: {info.get('path', 'N/A')}")

        if "size_formatted" in info:
            lines.append(f"Size: {info['size_formatted']}")
        elif "total_size_formatted" in info:
            lines.append(f"Total Size: {info['total_size_formatted']}")

        if "file_count" in info:
            lines.append(f"Files: {info['file_count']}")
        if "subfolder_count" in info:
            lines.append(f"Subfolders: {info['subfolder_count']}")
        if "category" in info:
            lines.append(f"Category: {info['category']}")
        if "modified" in info:
            lines.append(f"Modified: {info['modified']}")
        if "created" in info:
            lines.append(f"Created: {info['created']}")

        return "\n".join(lines)
