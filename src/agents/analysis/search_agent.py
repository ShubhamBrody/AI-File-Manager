"""SearchAgent — Natural language and pattern-based file search."""

from __future__ import annotations

from typing import Any

from loguru import logger

from src.agents.base_agent import AgentResult, AgentTask, BaseAgent
from src.constants.agent_types import AgentMode, AgentType
from src.utils.file_utils import format_size


class SearchAgent(BaseAgent):
    """Searches the file index using patterns or LLM-interpreted queries."""

    name = "search"
    description = "Searches for files by name, type, size, date, or natural language"
    agent_type = AgentType.SEARCH
    mode = AgentMode.ASK

    def execute(self, task: AgentTask) -> AgentResult:
        if not self.file_index:
            return self._error("File index not available — run a scan first")

        params = task.params
        results = self.file_index.search_files(
            name_pattern=params.get("name_pattern"),
            category=params.get("category"),
            extension=params.get("extension"),
            min_size=params.get("min_size"),
            max_size=params.get("max_size"),
            drive=params.get("drive"),
            path_pattern=params.get("path_pattern"),
            limit=params.get("limit", 50),
        )

        if not results:
            return self._success(data=[], message="No files found matching your search criteria.")

        total_size = sum(f.get("size", 0) for f in results)
        lines = [f"**Found {len(results)} files** ({format_size(total_size)} total)\n"]

        for f in results[:20]:
            lines.append(f"  - **{f['name']}** ({format_size(f.get('size', 0))}) — {f['path']}")
        if len(results) > 20:
            lines.append(f"\n  ... and {len(results) - 20} more results")

        return self._success(data=results, message="\n".join(lines))
