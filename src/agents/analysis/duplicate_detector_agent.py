"""DuplicateDetectorAgent — Multi-phase duplicate file detection."""

from __future__ import annotations

from typing import Any

from loguru import logger

from src.agents.base_agent import AgentResult, AgentTask, BaseAgent
from src.constants.agent_types import AgentMode, AgentType
from src.utils.file_utils import format_size
from src.utils.hash_utils import hash_file, partial_hash


class DuplicateDetectorAgent(BaseAgent):
    """Finds duplicate files using a 3-phase approach: size → partial hash → full hash."""

    name = "duplicate_detector"
    description = "Finds duplicate files across drives using content hashing"
    agent_type = AgentType.DUPLICATE_DETECTOR
    mode = AgentMode.ASK

    def execute(self, task: AgentTask) -> AgentResult:
        if not self.file_index:
            return self._error("File index not available — run a scan first")

        min_size = task.params.get("min_size", 1024 * 1024)  # 1MB default

        # Phase 1: Group by file size
        size_groups = self.file_index.get_files_by_size_group()
        size_groups = [(s, paths) for s, paths in size_groups if s >= min_size]

        if not size_groups:
            return self._success(
                data={"duplicates": [], "count": 0},
                message="No potential duplicates found.",
            )

        logger.info("Phase 1: {} size groups with potential duplicates", len(size_groups))

        # Phase 2: Partial hash (first 4KB)
        partial_groups: list[tuple[int, list[str]]] = []
        for size, paths in size_groups:
            hash_map: dict[str, list[str]] = {}
            for path in paths:
                h = partial_hash(path)
                if h:
                    hash_map.setdefault(h, []).append(path)
            for h, matched_paths in hash_map.items():
                if len(matched_paths) >= 2:
                    partial_groups.append((size, matched_paths))

        logger.info("Phase 2: {} partial hash groups", len(partial_groups))

        # Phase 3: Full hash confirmation
        duplicates: list[dict[str, Any]] = []
        total_wasted = 0

        for size, paths in partial_groups:
            hash_map: dict[str, list[str]] = {}
            for path in paths:
                h = hash_file(path)
                if h:
                    hash_map.setdefault(h, []).append(path)
            for h, matched_paths in hash_map.items():
                if len(matched_paths) >= 2:
                    wasted = size * (len(matched_paths) - 1)
                    total_wasted += wasted
                    duplicates.append({
                        "hash": h,
                        "size": size,
                        "size_formatted": format_size(size),
                        "paths": matched_paths,
                        "count": len(matched_paths),
                        "wasted_space": wasted,
                    })

        # Sort by wasted space descending
        duplicates.sort(key=lambda d: d["wasted_space"], reverse=True)

        lines = [
            f"**Found {len(duplicates)} duplicate groups**",
            f"Wasted space: **{format_size(total_wasted)}**\n",
        ]
        for dup in duplicates[:10]:
            lines.append(f"  **{dup['size_formatted']}** × {dup['count']} copies:")
            for p in dup["paths"]:
                lines.append(f"    - {p}")
        if len(duplicates) > 10:
            lines.append(f"\n  ... and {len(duplicates) - 10} more duplicate groups")

        return self._success(
            data={"duplicates": duplicates, "total_wasted": total_wasted},
            message="\n".join(lines),
        )
