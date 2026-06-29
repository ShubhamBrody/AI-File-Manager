"""YAML configuration loader with defaults."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


_config: dict[str, Any] | None = None


def _find_config_path() -> Path:
    """Locate config.yaml relative to the project root."""
    # Walk up from this file until we find config.yaml
    current = Path(__file__).resolve().parent
    for _ in range(5):
        candidate = current / "config.yaml"
        if candidate.exists():
            return candidate
        current = current.parent
    # Fallback: current working directory
    return Path.cwd() / "config.yaml"


def load_config(path: str | Path | None = None) -> dict[str, Any]:
    """Load and cache configuration from YAML file."""
    global _config
    if _config is not None and path is None:
        return _config

    config_path = Path(path) if path else _find_config_path()

    if config_path.exists():
        with open(config_path, "r", encoding="utf-8") as f:
            _config = yaml.safe_load(f) or {}
    else:
        _config = {}

    return _config


def get(key: str, default: Any = None) -> Any:
    """Get a nested config value using dot notation.

    Example: get("llm.model") → config["llm"]["model"]
    """
    cfg = load_config()
    keys = key.split(".")
    current: Any = cfg
    for k in keys:
        if isinstance(current, dict):
            current = current.get(k)
        else:
            return default
        if current is None:
            return default
    return current


def get_data_dir() -> Path:
    """Get the data directory, creating it if needed."""
    db_path = get("database.path", "data/file_manager.db")
    data_dir = Path(db_path).parent
    if not data_dir.is_absolute():
        data_dir = _find_config_path().parent / data_dir
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir


def get_log_dir() -> Path:
    """Get the log directory, creating it if needed."""
    log_file = get("logging.file", "logs/ai_file_manager.log")
    log_dir = Path(log_file).parent
    if not log_dir.is_absolute():
        log_dir = _find_config_path().parent / log_dir
    log_dir.mkdir(parents=True, exist_ok=True)
    return log_dir
