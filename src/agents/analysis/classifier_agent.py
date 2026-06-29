"""ClassifierAgent — Identifies file/folder categories using extensions + LLM fallback."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from loguru import logger

from src.agents.base_agent import AgentResult, AgentTask, BaseAgent
from src.constants.agent_types import AgentMode, AgentType
from src.constants.file_categories import EXTENSION_CATEGORY_MAP, FileCategory
from src.llm.response_parser import extract_json


class ClassifierAgent(BaseAgent):
    """Classifies files and folders by type/category.

    Uses extension-based lookup for 90%+ files; LLM fallback for ambiguous cases.
    """

    name = "classifier"
    description = "Identifies what type of content files and folders contain"
    agent_type = AgentType.CLASSIFIER
    mode = AgentMode.ASK

    def execute(self, task: AgentTask) -> AgentResult:
        paths = task.target_paths
        if not paths:
            return self._error("No paths provided for classification")

        results: dict[str, dict[str, Any]] = {}
        ambiguous: list[str] = []

        for path in paths:
            p = Path(path)
            if p.is_file():
                category = self._classify_file(p)
                if category == FileCategory.UNKNOWN:
                    ambiguous.append(path)
                results[path] = {
                    "category": category.value,
                    "method": "extension",
                }
            elif p.is_dir():
                category, confidence = self._classify_folder(p)
                results[path] = {
                    "category": category.value,
                    "method": "content_analysis",
                    "confidence": confidence,
                }

        # LLM fallback for ambiguous files
        if ambiguous and self.llm:
            llm_results = self._classify_with_llm(ambiguous)
            results.update(llm_results)

        classified = sum(1 for r in results.values() if r["category"] != "unknown")
        return self._success(
            data=results,
            message=f"Classified {classified}/{len(paths)} items",
        )

    def _classify_file(self, path: Path) -> FileCategory:
        """Classify by extension (fast path)."""
        ext = path.suffix.lower()
        return EXTENSION_CATEGORY_MAP.get(ext, FileCategory.UNKNOWN)

    def _classify_folder(self, path: Path) -> tuple[FileCategory, float]:
        """Classify a folder by analyzing its contents."""
        category_counts: dict[FileCategory, int] = {}
        total = 0

        try:
            for item in path.iterdir():
                if item.is_file():
                    cat = self._classify_file(item)
                    category_counts[cat] = category_counts.get(cat, 0) + 1
                    total += 1
                if total >= 100:  # Sample first 100 files
                    break
        except (PermissionError, OSError):
            return FileCategory.UNKNOWN, 0.0

        if total == 0:
            return FileCategory.UNKNOWN, 0.0

        # Find dominant category
        dominant = max(category_counts, key=lambda c: category_counts[c])
        confidence = category_counts[dominant] / total

        if dominant == FileCategory.UNKNOWN or confidence < 0.3:
            return FileCategory.UNKNOWN, confidence

        return dominant, confidence

    def _classify_with_llm(self, paths: list[str]) -> dict[str, dict[str, Any]]:
        """Use LLM to classify ambiguous files."""
        results: dict[str, dict[str, Any]] = {}

        for path in paths[:20]:  # Limit LLM calls
            file_info = f"Path: {path}, Name: {Path(path).name}"
            try:
                prompt_template = self._load_prompt("file_classification.txt")
                prompt = prompt_template.replace("{file_info}", file_info)
                response = self.llm.classify(prompt)
                parsed = extract_json(response)
                if parsed and "category" in parsed:
                    results[path] = {
                        "category": parsed["category"],
                        "method": "llm",
                        "confidence": parsed.get("confidence", 0.5),
                        "reasoning": parsed.get("reasoning", ""),
                    }
            except Exception as e:
                logger.warning("LLM classification failed for {}: {}", path, e)

        return results

    def _load_prompt(self, filename: str) -> str:
        """Load a prompt template."""
        prompt_path = Path(__file__).resolve().parents[2] / "llm" / "prompts" / filename
        if prompt_path.exists():
            return prompt_path.read_text(encoding="utf-8")
        return ""
