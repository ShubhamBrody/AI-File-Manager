"""Drive discovery and disk space utilities (Windows-focused)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import psutil


@dataclass
class DriveInfo:
    """Information about a mounted drive/partition."""

    letter: str          # e.g., "C:\\"
    label: str           # Volume label
    fstype: str          # e.g., "NTFS"
    total: int           # Total bytes
    used: int            # Used bytes
    free: int            # Free bytes
    percent_used: float  # 0-100

    @property
    def total_formatted(self) -> str:
        from src.utils.file_utils import format_size
        return format_size(self.total)

    @property
    def used_formatted(self) -> str:
        from src.utils.file_utils import format_size
        return format_size(self.used)

    @property
    def free_formatted(self) -> str:
        from src.utils.file_utils import format_size
        return format_size(self.free)

    def to_dict(self) -> dict[str, Any]:
        return {
            "letter": self.letter,
            "label": self.label,
            "fstype": self.fstype,
            "total": self.total,
            "total_formatted": self.total_formatted,
            "used": self.used,
            "used_formatted": self.used_formatted,
            "free": self.free,
            "free_formatted": self.free_formatted,
            "percent_used": self.percent_used,
        }


def discover_drives() -> list[DriveInfo]:
    """Discover all mounted drives/partitions on the system."""
    drives: list[DriveInfo] = []
    for partition in psutil.disk_partitions(all=False):
        # Skip non-fixed drives (CD-ROM, network, etc.) unless they have a mountpoint
        if not partition.mountpoint:
            continue
        try:
            usage = psutil.disk_usage(partition.mountpoint)
            drives.append(
                DriveInfo(
                    letter=partition.mountpoint,
                    label=partition.device,
                    fstype=partition.fstype,
                    total=usage.total,
                    used=usage.used,
                    free=usage.free,
                    percent_used=usage.percent,
                )
            )
        except (PermissionError, OSError):
            # Drive not ready (e.g., empty card reader)
            continue
    return drives


def get_drive_for_path(filepath: str) -> DriveInfo | None:
    """Get the drive that contains the given path."""
    import os

    path = os.path.abspath(filepath)
    drives = discover_drives()

    # Find the drive with the longest matching mountpoint
    best_match: DriveInfo | None = None
    best_len = 0
    for drive in drives:
        mount = drive.letter.rstrip("\\")
        if path.lower().startswith(mount.lower()) and len(mount) > best_len:
            best_match = drive
            best_len = len(mount)
    return best_match
