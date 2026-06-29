"""Parse structured JSON from LLM text responses."""

from __future__ import annotations

import json
import re
from typing import Any

from loguru import logger


def extract_json(text: str) -> dict[str, Any] | None:
    """Extract the first JSON object from LLM text output.

    Handles common LLM quirks: markdown code fences, trailing text, etc.
    """
    # Try 1: Direct parse
    try:
        return json.loads(text.strip())
    except json.JSONDecodeError:
        pass

    # Try 2: Extract from markdown code fence ```json ... ```
    fence_match = re.search(r"```(?:json)?\s*\n?(.*?)\n?\s*```", text, re.DOTALL)
    if fence_match:
        try:
            return json.loads(fence_match.group(1).strip())
        except json.JSONDecodeError:
            pass

    # Try 3: Find first { ... } block (greedy from first { to last })
    brace_match = re.search(r"\{.*\}", text, re.DOTALL)
    if brace_match:
        try:
            return json.loads(brace_match.group(0))
        except json.JSONDecodeError:
            pass

    logger.warning("Could not extract JSON from LLM response: {}...", text[:200])
    return None


def extract_list(text: str) -> list[Any] | None:
    """Extract a JSON array from LLM text output."""
    # Try direct parse
    try:
        result = json.loads(text.strip())
        if isinstance(result, list):
            return result
    except json.JSONDecodeError:
        pass

    # Try markdown fence
    fence_match = re.search(r"```(?:json)?\s*\n?(.*?)\n?\s*```", text, re.DOTALL)
    if fence_match:
        try:
            result = json.loads(fence_match.group(1).strip())
            if isinstance(result, list):
                return result
        except json.JSONDecodeError:
            pass

    # Find first [ ... ] block
    bracket_match = re.search(r"\[.*\]", text, re.DOTALL)
    if bracket_match:
        try:
            result = json.loads(bracket_match.group(0))
            if isinstance(result, list):
                return result
        except json.JSONDecodeError:
            pass

    return None


def safe_parse_intent(text: str) -> dict[str, Any]:
    """Parse an intent classification response with fallback defaults."""
    result = extract_json(text)
    if result is None:
        return {
            "mode": "ask",
            "intent": "unclear",
            "entities": {},
            "confidence": 0.0,
        }
    # Ensure required keys exist
    result.setdefault("mode", "ask")
    result.setdefault("intent", "unclear")
    result.setdefault("entities", {})
    result.setdefault("confidence", 0.5)
    return result
