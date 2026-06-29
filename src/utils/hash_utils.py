"""File hashing utilities for duplicate detection."""

from __future__ import annotations

import hashlib
from pathlib import Path

# 64KB read chunks for hashing large files
_CHUNK_SIZE = 65536
# First 4KB for quick partial hash
_PARTIAL_SIZE = 4096


def hash_file(filepath: str | Path, algorithm: str = "md5") -> str | None:
    """Compute full hash of a file using chunked reading.

    Returns hex digest string, or None if the file is inaccessible.
    """
    try:
        h = hashlib.new(algorithm)
        with open(filepath, "rb") as f:
            while True:
                chunk = f.read(_CHUNK_SIZE)
                if not chunk:
                    break
                h.update(chunk)
        return h.hexdigest()
    except (OSError, PermissionError, ValueError):
        return None


def partial_hash(filepath: str | Path, algorithm: str = "md5") -> str | None:
    """Compute hash of only the first 4KB of a file (fast filter for duplicates).

    Returns hex digest string, or None if the file is inaccessible.
    """
    try:
        h = hashlib.new(algorithm)
        with open(filepath, "rb") as f:
            data = f.read(_PARTIAL_SIZE)
            if data:
                h.update(data)
        return h.hexdigest()
    except (OSError, PermissionError, ValueError):
        return None
