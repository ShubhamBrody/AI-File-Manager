"""SegregationAgent — Determines which folders are standalone and safe to move."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from loguru import logger

from src.agents.base_agent import AgentResult, AgentTask, BaseAgent, ActionSafety
from src.constants.agent_types import AgentMode, AgentType
from src.utils.file_utils import format_size, is_protected_path


class SegregationAgent(BaseAgent):
    """Analyzes folders to determine if they're standalone and safe to relocate."""

    name = "segregation"
    description = "Determines which folders are self-contained and safe to move or delete"
    agent_type = AgentType.SEGREGATION
    mode = AgentMode.ASK

    def execute(self, task: AgentTask) -> AgentResult:
        paths = task.target_paths
        if not paths:
            return self._error("No paths provided for segregation analysis")

        results: list[dict[str, Any]] = []

        for path in paths:
            if not os.path.isdir(path):
                continue
            analysis = self._analyze_folder(path)
            results.append(analysis)

        safe_count = sum(1 for r in results if r["safety"] == ActionSafety.SAFE.value)
        caution_count = sum(1 for r in results if r["safety"] == ActionSafety.CAUTION.value)
        unsafe_count = sum(1 for r in results if r["safety"] == ActionSafety.UNSAFE.value)

        lines = [
            f"**Segregation Analysis** — {len(results)} folders analyzed",
            f"  Safe to move: {safe_count}",
            f"  Move with caution: {caution_count}",
            f"  Unsafe to move: {unsafe_count}\n",
        ]

        for r in results:
            icon = {"safe": "✅", "caution": "⚠️", "unsafe": "❌"}.get(r["safety"], "❓")
            lines.append(f"  {icon} **{r['name']}** — {r['safety']}")
            for reason in r.get("reasons", []):
                lines.append(f"      {reason}")

        return self._success(data=results, message="\n".join(lines))

    def _analyze_folder(self, path: str) -> dict[str, Any]:
        """Analyze a single folder for movability."""
        name = os.path.basename(path)
        reasons: list[str] = []
        safety = ActionSafety.SAFE

        # Check 1: Protected path
        if is_protected_path(path):
            return {
                "path": path,
                "name": name,
                "safety": ActionSafety.UNSAFE.value,
                "reasons": ["System-protected directory"],
            }

        # Check 2: Contains symlinks/junctions pointing outside
        has_external_links = False
        try:
            for root, dirs, files in os.walk(path):
                for item in dirs + files:
                    full = os.path.join(root, item)
                    if os.path.islink(full):
                        target = os.path.realpath(full)
                        if not target.startswith(path):
                            has_external_links = True
                            reasons.append(f"Contains external symlink: {item} → {target}")
                            break
                if has_external_links:
                    break
        except (PermissionError, OSError):
            reasons.append("Permission denied during analysis")
            safety = ActionSafety.CAUTION

        if has_external_links:
            safety = ActionSafety.CAUTION

        # Check 3: Looks like an installed application
        app_indicators = {
            "uninstall.exe", "unins000.exe", "uninst.exe",
            "setup.exe", "install.exe",
        }
        try:
            top_level_files = {f.lower() for f in os.listdir(path) if os.path.isfile(os.path.join(path, f))}
            if top_level_files & app_indicators:
                safety = ActionSafety.UNSAFE
                reasons.append("Contains installer/uninstaller — likely an installed application")
        except (PermissionError, OSError):
            pass

        # Check 4: Contains registry-related files
        registry_indicators = {".reg", ".msi"}
        try:
            has_registry = any(
                os.path.splitext(f)[1].lower() in registry_indicators
                for f in os.listdir(path)
                if os.path.isfile(os.path.join(path, f))
            )
            if has_registry:
                safety = ActionSafety.CAUTION
                reasons.append("Contains registry or installer files")
        except (PermissionError, OSError):
            pass

        # Check 5: Folder size (info only)
        try:
            total_size = sum(
                os.path.getsize(os.path.join(r, f))
                for r, _, files in os.walk(path)
                for f in files
            )
        except (PermissionError, OSError):
            total_size = 0

        if not reasons:
            reasons.append("Self-contained folder, safe to relocate")

        return {
            "path": path,
            "name": name,
            "safety": safety.value,
            "reasons": reasons,
            "size": total_size,
            "size_formatted": format_size(total_size),
        }
