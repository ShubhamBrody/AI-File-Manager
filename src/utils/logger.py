"""Loguru-based logging setup."""

from __future__ import annotations

import sys

from loguru import logger

from src.utils.config import get, get_log_dir


_initialized = False


def setup_logging() -> None:
    """Configure loguru with file rotation and console output."""
    global _initialized
    if _initialized:
        return

    # Remove default handler
    logger.remove()

    level = get("logging.level", "INFO")
    rotation = get("logging.rotation", "10 MB")
    retention = get("logging.retention", "7 days")
    log_file = get("logging.file", "logs/ai_file_manager.log")

    log_dir = get_log_dir()
    log_path = log_dir / log_file.split("/")[-1]

    # Console handler (colorized)
    logger.add(
        sys.stderr,
        level=level,
        format="<green>{time:HH:mm:ss}</green> | <level>{level:<8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>",
        colorize=True,
    )

    # File handler (with rotation)
    logger.add(
        str(log_path),
        level=level,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level:<8} | {name}:{function}:{line} - {message}",
        rotation=rotation,
        retention=retention,
        encoding="utf-8",
    )

    _initialized = True
    logger.info("Logging initialized — level={}, file={}", level, log_path)
