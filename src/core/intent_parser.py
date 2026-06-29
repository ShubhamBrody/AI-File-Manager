"""Intent Parser — Uses LLM to classify user messages into structured intents."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from loguru import logger

from src.constants.agent_types import UserIntent
from src.llm.response_parser import safe_parse_intent


# Fallback keyword-based intent detection (works without LLM)
_KEYWORD_MAP: dict[str, UserIntent] = {
    # Ask
    "how many": UserIntent.COUNT_FILES,
    "count": UserIntent.COUNT_FILES,
    "number of": UserIntent.COUNT_FILES,
    "disk space": UserIntent.SPACE_BREAKDOWN,
    "storage": UserIntent.SPACE_BREAKDOWN,
    "space": UserIntent.SPACE_BREAKDOWN,
    "taking space": UserIntent.SPACE_BREAKDOWN,
    "taking up space": UserIntent.SPACE_BREAKDOWN,
    "taking most": UserIntent.SPACE_BREAKDOWN,
    "using space": UserIntent.SPACE_BREAKDOWN,
    "consuming space": UserIntent.SPACE_BREAKDOWN,
    "almost full": UserIntent.SPACE_BREAKDOWN,
    "almost filled": UserIntent.SPACE_BREAKDOWN,
    "is full": UserIntent.SPACE_BREAKDOWN,
    "is filled": UserIntent.SPACE_BREAKDOWN,
    "running out of space": UserIntent.SPACE_BREAKDOWN,
    "low on space": UserIntent.SPACE_BREAKDOWN,
    "no space": UserIntent.SPACE_BREAKDOWN,
    "free space": UserIntent.SPACE_BREAKDOWN,
    "disk usage": UserIntent.SPACE_BREAKDOWN,
    "what's using": UserIntent.SPACE_BREAKDOWN,
    "what is using": UserIntent.SPACE_BREAKDOWN,
    "what's taking": UserIntent.SPACE_BREAKDOWN,
    "what is taking": UserIntent.SPACE_BREAKDOWN,
    "why is": UserIntent.SPACE_BREAKDOWN,
    "largest files": UserIntent.SPACE_BREAKDOWN,
    "biggest files": UserIntent.SPACE_BREAKDOWN,
    "heavy files": UserIntent.SPACE_BREAKDOWN,
    "drives": UserIntent.LIST_DRIVES,
    "drive info": UserIntent.LIST_DRIVES,
    "show drives": UserIntent.LIST_DRIVES,
    "list drives": UserIntent.LIST_DRIVES,
    "info": UserIntent.FILE_INFO,
    "properties": UserIntent.FILE_INFO,
    "details": UserIntent.FILE_INFO,
    "find": UserIntent.FIND_FILES,
    "search": UserIntent.FIND_FILES,
    "where": UserIntent.FIND_FILES,
    "duplicate": UserIntent.FIND_DUPLICATES,
    "duplicates": UserIntent.FIND_DUPLICATES,
    "idle": UserIntent.FIND_IDLE,
    "unused": UserIntent.FIND_IDLE,
    "stale": UserIntent.FIND_IDLE,
    "old files": UserIntent.FIND_IDLE,
    "not used": UserIntent.FIND_IDLE,
    "breakdown": UserIntent.SPACE_BREAKDOWN,
    # Perform
    "organize": UserIntent.ORGANIZE_FILES,
    "sort": UserIntent.ORGANIZE_FILES,
    "arrange": UserIntent.ORGANIZE_FILES,
    "clean": UserIntent.CLEANUP_JUNK,
    "cleanup": UserIntent.CLEANUP_JUNK,
    "junk": UserIntent.CLEANUP_JUNK,
    "temp": UserIntent.CLEANUP_JUNK,
    "delete": UserIntent.DELETE_FILES,
    "remove": UserIntent.DELETE_FILES,
    "move": UserIntent.MOVE_FILES,
    "transfer": UserIntent.MOVE_FILES,
    "rename": UserIntent.RENAME_FILES,
    "create folder": UserIntent.CREATE_FOLDERS,
    "make folder": UserIntent.CREATE_FOLDERS,
    "new folder": UserIntent.CREATE_FOLDERS,
    "archive": UserIntent.ARCHIVE_FILES,
    "compress": UserIntent.ARCHIVE_FILES,
    "zip": UserIntent.ARCHIVE_FILES,
    # Meta
    "hello": UserIntent.GREETING,
    "hi": UserIntent.GREETING,
    "hey": UserIntent.GREETING,
    "help": UserIntent.HELP,
    "what can you do": UserIntent.HELP,
}

# Category keyword extraction
_CATEGORY_KEYWORDS: dict[str, str] = {
    "movie": "movies",
    "movies": "movies",
    "video": "movies",
    "videos": "movies",
    "film": "movies",
    "music": "music",
    "song": "music",
    "songs": "music",
    "audio": "music",
    "image": "images",
    "images": "images",
    "photo": "images",
    "photos": "images",
    "picture": "images",
    "document": "documents",
    "documents": "documents",
    "pdf": "documents",
    "game": "games",
    "games": "games",
    "software": "software",
    "program": "software",
    "installer": "software",
    "setup": "software",
    "code": "code",
    "archive": "archives",
    "zip": "archives",
    "ebook": "ebooks",
    "book": "ebooks",
}


class IntentParser:
    """Parses user messages into structured intents using LLM + keyword fallback."""

    def __init__(self, llm: Any = None):
        self.llm = llm
        self._prompt_template = self._load_prompt()

    def parse(self, message: str) -> dict[str, Any]:
        """Parse a user message into a structured intent.

        Returns: {"mode": ..., "intent": ..., "entities": {...}, "confidence": ...}
        """
        # Try LLM first
        if self.llm:
            try:
                result = self._parse_with_llm(message)
                if result.get("confidence", 0) >= 0.5:
                    return result
            except Exception as e:
                logger.warning("LLM intent parsing failed, falling back to keywords: {}", e)

        # Keyword fallback
        return self._parse_with_keywords(message)

    def _parse_with_llm(self, message: str) -> dict[str, Any]:
        """Use LLM for intent classification."""
        prompt = self._prompt_template.replace("{user_message}", message)
        response = self.llm.classify(prompt)
        return safe_parse_intent(response)

    def _parse_with_keywords(self, message: str) -> dict[str, Any]:
        """Keyword-based fallback intent detection."""
        lower = message.lower()

        # Detect intent
        detected_intent = UserIntent.UNCLEAR
        for keyword, intent in _KEYWORD_MAP.items():
            if keyword in lower:
                detected_intent = intent
                break

        # Determine mode
        mode = "ask"
        if detected_intent in {
            UserIntent.ORGANIZE_FILES, UserIntent.DELETE_FILES,
            UserIntent.MOVE_FILES, UserIntent.RENAME_FILES,
            UserIntent.CREATE_FOLDERS, UserIntent.CLEANUP_JUNK,
            UserIntent.ARCHIVE_FILES,
        }:
            mode = "perform"

        # Extract entities
        entities: dict[str, Any] = {}

        # Category
        for keyword, cat in _CATEGORY_KEYWORDS.items():
            if keyword in lower:
                entities["category"] = cat
                break

        # Drive letter — handles "C:", "C:\", "C drive", "D: drive"
        import re
        drive_match = re.search(r'\b([A-Za-z])(?::\s*(?:drive|\\)?|\s+drive)\b', message, re.IGNORECASE)
        if drive_match:
            entities["drive"] = drive_match.group(1).upper() + ":\\"

        return {
            "mode": mode,
            "intent": detected_intent.value,
            "entities": entities,
            "confidence": 0.7 if detected_intent != UserIntent.UNCLEAR else 0.1,
        }

    def _load_prompt(self) -> str:
        prompt_path = Path(__file__).resolve().parents[1] / "llm" / "prompts" / "intent_classification.txt"
        if prompt_path.exists():
            return prompt_path.read_text(encoding="utf-8")
        return "Classify this user message as a file management intent: {user_message}"
