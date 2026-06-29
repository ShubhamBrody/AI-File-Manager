"""File type detection, size formatting, and path utilities."""

from __future__ import annotations

import os
import stat
from datetime import datetime
from pathlib import Path
from typing import Any

from src.constants.file_categories import (
    EXTENSION_CATEGORY_MAP,
    JUNK_FILENAMES,
    FileCategory,
)


def get_file_category(filepath: str | Path) -> FileCategory:
    """Classify a file by its extension."""
    ext = Path(filepath).suffix.lower()
    return EXTENSION_CATEGORY_MAP.get(ext, FileCategory.UNKNOWN)


def is_junk_file(filepath: str | Path) -> bool:
    """Check if a file is a well-known junk/system file."""
    name = Path(filepath).name.lower()
    return name in JUNK_FILENAMES


def format_size(size_bytes: int | float) -> str:
    """Human-readable file size (e.g., '1.5 GB')."""
    if size_bytes < 0:
        return "0 B"
    units = ["B", "KB", "MB", "GB", "TB", "PB"]
    size = float(size_bytes)
    for unit in units:
        if abs(size) < 1024.0:
            if unit == "B":
                return f"{int(size)} {unit}"
            return f"{size:.2f} {unit}"
        size /= 1024.0
    return f"{size:.2f} EB"


def get_file_info(filepath: str | Path) -> dict[str, Any] | None:
    """Get detailed file metadata. Returns None if file is inaccessible."""
    path = Path(filepath)
    try:
        st = path.stat()
        return {
            "path": str(path),
            "name": path.name,
            "extension": path.suffix.lower(),
            "size": st.st_size,
            "size_formatted": format_size(st.st_size),
            "created": datetime.fromtimestamp(st.st_ctime).isoformat(),
            "modified": datetime.fromtimestamp(st.st_mtime).isoformat(),
            "accessed": datetime.fromtimestamp(st.st_atime).isoformat(),
            "is_hidden": bool(st.st_file_attributes & stat.FILE_ATTRIBUTE_HIDDEN)
            if hasattr(st, "st_file_attributes")
            else path.name.startswith("."),
            "is_readonly": not os.access(str(path), os.W_OK),
            "category": get_file_category(path).value,
        }
    except (OSError, PermissionError):
        return None


def get_folder_info(dirpath: str | Path) -> dict[str, Any] | None:
    """Get folder metadata (non-recursive for basic info)."""
    path = Path(dirpath)
    try:
        st = path.stat()
        children = list(path.iterdir())
        return {
            "path": str(path),
            "name": path.name,
            "created": datetime.fromtimestamp(st.st_ctime).isoformat(),
            "modified": datetime.fromtimestamp(st.st_mtime).isoformat(),
            "file_count": sum(1 for c in children if c.is_file()),
            "subfolder_count": sum(1 for c in children if c.is_dir()),
        }
    except (OSError, PermissionError):
        return None


def get_folder_size_recursive(dirpath: str | Path) -> int:
    """Calculate total size of all files in a directory tree."""
    total = 0
    for root, _dirs, files in os.walk(str(dirpath)):
        for fname in files:
            try:
                total += os.path.getsize(os.path.join(root, fname))
            except (OSError, PermissionError):
                continue
    return total


def is_protected_path(filepath: str | Path, protected: list[str] | None = None) -> bool:
    """Check if a path is in a protected system directory."""
    from src.utils.config import get

    if protected is None:
        protected = get("safety.protected_paths", []) or []

    path_str = str(Path(filepath)).lower()
    return any(path_str.startswith(p.lower()) for p in protected)
