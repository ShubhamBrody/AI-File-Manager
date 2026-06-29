"""IdleDetectorAgent — Finds files that haven't been accessed in a long time."""

from __future__ import annotations

from typing import Any

from src.agents.base_agent import AgentResult, AgentTask, BaseAgent
from src.constants.agent_types import AgentMode, AgentType
from src.utils.config import get
from src.utils.file_utils import format_size, is_protected_path


class IdleDetectorAgent(BaseAgent):
    """Detects stale/unused files that are consuming disk space."""

    name = "idle_detector"
    description = "Finds files not accessed for a long time that may be safe to delete"
    agent_type = AgentType.IDLE_DETECTOR
    mode = AgentMode.ASK

    def execute(self, task: AgentTask) -> AgentResult:
        if not self.file_index:
            return self._error("File index not available — run a scan first")

        days = task.params.get("days", get("scanning.idle_threshold_days", 180))
        limit = task.params.get("limit", 100)

        idle_files = self.file_index.get_idle_files(days=days, limit=limit)

        # Filter out protected paths
        safe_idle = [f for f in idle_files if not is_protected_path(f["path"])]

        # Group by category
        by_category: dict[str, list[dict[str, Any]]] = {}
        total_size = 0
        for f in safe_idle:
            cat = f.get("category", "unknown")
            by_category.setdefault(cat, []).append(f)
            total_size += f.get("size", 0)

        lines = [
            f"**Found {len(safe_idle)} idle files** (not accessed in {days}+ days)",
            f"Total reclaimable space: **{format_size(total_size)}**\n",
        ]
        for cat, files in sorted(by_category.items(), key=lambda x: -sum(f.get("size", 0) for f in x[1])):
            cat_size = sum(f.get("size", 0) for f in files)
            lines.append(f"  **{cat}** — {len(files)} files, {format_size(cat_size)}")
            for f in files[:5]:  # Show top 5 per category
                lines.append(f"    - {f['name']} ({format_size(f.get('size', 0))})")
            if len(files) > 5:
                lines.append(f"    - ... and {len(files) - 5} more")

        return self._success(
            data={"idle_files": safe_idle, "by_category": {k: len(v) for k, v in by_category.items()}, "total_size": total_size},
            message="\n".join(lines),
        )
