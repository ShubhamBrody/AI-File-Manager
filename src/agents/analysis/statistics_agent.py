"""StatisticsAgent — Aggregate queries on the file index."""

from __future__ import annotations

from typing import Any

from src.agents.base_agent import AgentResult, AgentTask, BaseAgent
from src.constants.agent_types import AgentMode, AgentType
from src.utils.file_utils import format_size


class StatisticsAgent(BaseAgent):
    """Answers quantitative questions by querying the file index database."""

    name = "statistics"
    description = "Counts files, calculates sizes, and provides statistical breakdowns"
    agent_type = AgentType.STATISTICS
    mode = AgentMode.ASK

    def execute(self, task: AgentTask) -> AgentResult:
        if not self.file_index:
            return self._error("File index not available — run a scan first")

        intent = task.intent
        params = task.params
        category = params.get("category")
        drive = params.get("drive")

        if intent == "count_files":
            return self._handle_count(category, drive)
        elif intent == "disk_usage":
            return self._handle_disk_usage(category, drive)
        elif intent == "space_breakdown":
            return self._handle_breakdown(drive)
        else:
            return self._handle_general_stats(drive)

    def _handle_count(self, category: str | None, drive: str | None) -> AgentResult:
        """Handle file counting queries."""
        result = self.file_index.count_by_category(category=category, drive=drive)

        if isinstance(result, int):
            label = category or "total"
            msg = f"You have **{result:,}** {label} files"
            if drive:
                msg += f" on drive {drive}"
            return self._success(data={"count": result, "category": category}, message=msg)

        # All categories breakdown
        total = sum(result.values())
        lines = [f"**Total files indexed: {total:,}**\n"]
        for cat, count in sorted(result.items(), key=lambda x: -x[1]):
            lines.append(f"  - {cat}: {count:,}")
        return self._success(data=result, message="\n".join(lines))

    def _handle_disk_usage(self, category: str | None, drive: str | None) -> AgentResult:
        """Handle disk usage queries."""
        result = self.file_index.total_size_by_category(category=category, drive=drive)

        if isinstance(result, int):
            label = category or "all"
            msg = f"**{label.capitalize()}** files use **{format_size(result)}**"
            if drive:
                msg += f" on drive {drive}"
            return self._success(data={"size": result, "category": category}, message=msg)

        total = sum(result.values())
        lines = [f"**Total indexed size: {format_size(total)}**\n"]
        for cat, size in sorted(result.items(), key=lambda x: -x[1]):
            lines.append(f"  - {cat}: {format_size(size)}")
        return self._success(data=result, message="\n".join(lines))

    def _handle_breakdown(self, drive: str | None) -> AgentResult:
        """Full space breakdown by category."""
        counts = self.file_index.count_by_category(drive=drive)
        sizes = self.file_index.total_size_by_category(drive=drive)

        if not isinstance(counts, dict) or not isinstance(sizes, dict):
            return self._error("Could not retrieve breakdown")

        breakdown: list[dict[str, Any]] = []
        for cat in sorted(sizes.keys(), key=lambda c: -sizes.get(c, 0)):
            breakdown.append({
                "category": cat,
                "count": counts.get(cat, 0),
                "size": sizes.get(cat, 0),
                "size_formatted": format_size(sizes.get(cat, 0)),
            })

        total_size = sum(sizes.values())
        total_count = sum(counts.values())
        lines = [f"**Space Breakdown** ({format_size(total_size)} across {total_count:,} files)\n"]
        for item in breakdown:
            pct = (item["size"] / total_size * 100) if total_size > 0 else 0
            lines.append(f"  - **{item['category']}**: {item['size_formatted']} ({item['count']:,} files, {pct:.1f}%)")

        return self._success(data=breakdown, message="\n".join(lines))

    def _handle_general_stats(self, drive: str | None) -> AgentResult:
        """General statistics overview."""
        stats = self.file_index.get_total_stats(drive=drive)
        largest = self.file_index.get_largest_files(limit=5)

        msg_lines = [
            f"**File System Overview**",
            f"Total files indexed: {stats['file_count']:,}",
            f"Total size: {format_size(stats['total_size'])}",
        ]
        if largest:
            msg_lines.append("\n**Largest files:**")
            for f in largest:
                msg_lines.append(f"  - {f['name']} ({format_size(f['size'])}) — {f['path']}")

        return self._success(data=stats, message="\n".join(msg_lines))
