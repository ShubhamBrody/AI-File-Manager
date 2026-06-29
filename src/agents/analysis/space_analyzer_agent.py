"""SpaceAnalyzerAgent — Disk usage breakdown by drive and category."""

from __future__ import annotations

from typing import Any

from src.agents.base_agent import AgentResult, AgentTask, BaseAgent
from src.constants.agent_types import AgentMode, AgentType
from src.utils.drive_utils import discover_drives
from src.utils.file_utils import format_size


class SpaceAnalyzerAgent(BaseAgent):
    """Provides detailed disk space analysis across all drives."""

    name = "space_analyzer"
    description = "Analyzes disk space usage per drive and per category"
    agent_type = AgentType.SPACE_ANALYZER
    mode = AgentMode.ASK

    def execute(self, task: AgentTask) -> AgentResult:
        intent = task.intent

        if intent == "list_drives":
            return self._list_drives()

        drive = task.params.get("drive")
        return self._analyze_space(drive)

    def _list_drives(self) -> AgentResult:
        """List all drives with basic usage info."""
        drives = discover_drives()

        if not drives:
            return self._error("No drives detected")

        lines = ["**Available Drives:**\n"]
        drive_data: list[dict[str, Any]] = []

        for d in drives:
            bar_len = 20
            filled = int(d.percent_used / 100 * bar_len)
            bar = "█" * filled + "░" * (bar_len - filled)
            lines.append(
                f"  **{d.letter}** [{bar}] {d.percent_used:.1f}% used "
                f"({d.used_formatted} / {d.total_formatted}, {d.free_formatted} free)"
            )
            drive_data.append(d.to_dict())

        return self._success(data=drive_data, message="\n".join(lines))

    def _analyze_space(self, drive: str | None) -> AgentResult:
        """Detailed space analysis with category breakdown, largest files, top dirs."""
        drives = discover_drives()
        drive_data = [d.to_dict() for d in drives]

        result: dict[str, Any] = {"drives": drive_data}
        lines: list[str] = []

        # --- Drive overview ---
        for d in drives:
            if drive and not d.letter.lower().startswith(drive.lower()):
                continue
            bar_len = 25
            filled = int(d.percent_used / 100 * bar_len)
            bar = "█" * filled + "░" * (bar_len - filled)
            lines.append(
                f"**{d.letter}** ({d.label})\n"
                f"  [{bar}] {d.percent_used:.1f}%\n"
                f"  Total: {d.total_formatted} | Used: {d.used_formatted} | Free: {d.free_formatted}"
            )

        if not self.file_index:
            lines.insert(0, "**Disk Space Analysis**\n")
            lines.append("\n⚠️ *No indexed data. Run a scan first for detailed breakdown.*")
            return self._success(data=result, message="\n".join(lines))

        # Determine the target drive for detailed queries
        target_drive = drive

        # --- Category breakdown ---
        sizes = self.file_index.total_size_by_category(drive=target_drive)
        counts = self.file_index.count_by_category(drive=target_drive)
        if isinstance(sizes, dict) and sizes:
            total_indexed = sum(sizes.values())
            lines.append(f"\n**📊 Space by Category** ({format_size(total_indexed)} indexed):")
            result["categories"] = {}
            for cat, size in sorted(sizes.items(), key=lambda x: -x[1])[:12]:
                pct = (size / total_indexed * 100) if total_indexed > 0 else 0
                count = counts.get(cat, 0) if isinstance(counts, dict) else 0
                lines.append(f"  • **{cat}**: {format_size(size)} ({count:,} files, {pct:.1f}%)")
                result["categories"][cat] = {"size": size, "count": count}

        # --- Top directories ---
        top_dirs = self.file_index.get_largest_directories(drive=target_drive, limit=10)
        if top_dirs:
            lines.append("\n**📁 Largest Folders:**")
            result["top_directories"] = []
            for d_entry in top_dirs[:10]:
                dirname = d_entry["directory"]
                dsize = d_entry["size"]
                dcount = d_entry["file_count"]
                lines.append(f"  • `{dirname}` — {format_size(dsize)} ({dcount:,} files)")
                result["top_directories"].append(d_entry)

        # --- Largest individual files ---
        largest_files = self.file_index.get_largest_files(limit=10, drive=target_drive)
        if largest_files:
            lines.append("\n**📄 Largest Files:**")
            result["largest_files"] = []
            for f in largest_files[:10]:
                fpath = f.get("path", "")
                fname = f.get("name", "unknown")
                fsize = f.get("size", 0)
                fcat = f.get("category", "")
                lines.append(f"  • **{fname}** ({format_size(fsize)}) [{fcat}]")
                lines.append(f"    `{fpath}`")
                result["largest_files"].append({
                    "name": fname, "path": fpath,
                    "size": fsize, "category": fcat,
                })

        # --- Top extensions by space ---
        top_exts = self.file_index.get_top_extensions(drive=target_drive, limit=10)
        if top_exts:
            lines.append("\n**🔤 Top File Types by Size:**")
            result["top_extensions"] = []
            for ext_entry in top_exts[:10]:
                ext = ext_entry["extension"]
                esize = ext_entry["size"]
                ecount = ext_entry["file_count"]
                lines.append(f"  • **{ext}**: {format_size(esize)} ({ecount:,} files)")
                result["top_extensions"].append(ext_entry)

        lines.insert(0, "**Disk Space Analysis**\n")
        return self._success(data=result, message="\n".join(lines))
