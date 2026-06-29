"""ArchiveAgent — Compresses files and folders into archives."""

from __future__ import annotations

import os
import zipfile
from typing import Any

from loguru import logger

from src.agents.base_agent import AgentResult, AgentTask, BaseAgent, PendingAction
from src.constants.agent_types import AgentMode, AgentType
from src.utils.file_utils import format_size


class ArchiveAgent(BaseAgent):
    """Creates compressed archives (ZIP, 7z) from files and folders."""

    name = "archive"
    description = "Compresses files and folders into ZIP or 7z archives"
    agent_type = AgentType.ARCHIVE
    mode = AgentMode.PERFORM
    requires_confirmation = True

    def execute(self, task: AgentTask) -> AgentResult:
        paths = task.target_paths
        if not paths:
            return self._error("No paths provided for archiving")

        output_path = task.params.get("output")
        archive_format = task.params.get("format", "zip")
        compression = task.params.get("compression", "default")

        # Auto-generate output name if not provided
        if not output_path:
            if len(paths) == 1:
                base = os.path.splitext(paths[0])[0] if os.path.isfile(paths[0]) else paths[0]
                output_path = f"{base}.{archive_format}"
            else:
                output_path = os.path.join(
                    os.path.dirname(paths[0]),
                    f"archive.{archive_format}",
                )

        # Calculate total input size
        total_size = 0
        valid_paths: list[str] = []
        for p in paths:
            if os.path.exists(p):
                valid_paths.append(p)
                if os.path.isfile(p):
                    total_size += os.path.getsize(p)
                elif os.path.isdir(p):
                    for root, _, files in os.walk(p):
                        for f in files:
                            try:
                                total_size += os.path.getsize(os.path.join(root, f))
                            except OSError:
                                continue

        if not valid_paths:
            return self._error("None of the provided paths exist")

        pending = [PendingAction(
            action_type="archive",
            target_path=output_path,
            description=f"Create {archive_format.upper()} archive: {os.path.basename(output_path)} ({format_size(total_size)} input)",
            details={
                "sources": valid_paths,
                "output": output_path,
                "format": archive_format,
                "input_size": total_size,
            },
            reversible=True,
            estimated_impact=f"Will create archive from {format_size(total_size)} of files",
        )]

        if task.options.get("confirmed"):
            return self._execute_archive(pending[0])

        return self._needs_confirmation(pending, message=f"Create {archive_format.upper()} archive from {len(valid_paths)} items ({format_size(total_size)})")

    def _execute_archive(self, action: PendingAction) -> AgentResult:
        """Create the archive."""
        fmt = action.details["format"]
        output = action.details["output"]
        sources = action.details["sources"]

        try:
            if fmt == "zip":
                return self._create_zip(sources, output)
            elif fmt == "7z":
                return self._create_7z(sources, output)
            else:
                return self._error(f"Unsupported archive format: {fmt}")
        except Exception as e:
            return self._error(f"Archive creation failed: {e}")

    def _create_zip(self, sources: list[str], output: str) -> AgentResult:
        """Create a ZIP archive."""
        file_count = 0

        with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as zf:
            for source in sources:
                if os.path.isfile(source):
                    zf.write(source, os.path.basename(source))
                    file_count += 1
                elif os.path.isdir(source):
                    base_name = os.path.basename(source)
                    for root, _, files in os.walk(source):
                        for fname in files:
                            filepath = os.path.join(root, fname)
                            arcname = os.path.join(
                                base_name,
                                os.path.relpath(filepath, source),
                            )
                            zf.write(filepath, arcname)
                            file_count += 1

        output_size = os.path.getsize(output)
        logger.info("Created ZIP: {} ({}, {} files)", output, format_size(output_size), file_count)

        return self._success(
            data={"output": output, "size": output_size, "file_count": file_count},
            message=f"Created archive: {os.path.basename(output)} ({format_size(output_size)}, {file_count} files)",
        )

    def _create_7z(self, sources: list[str], output: str) -> AgentResult:
        """Create a 7z archive."""
        try:
            import py7zr

            file_count = 0
            with py7zr.SevenZipFile(output, "w") as archive:
                for source in sources:
                    if os.path.isfile(source):
                        archive.write(source, os.path.basename(source))
                        file_count += 1
                    elif os.path.isdir(source):
                        archive.writeall(source, os.path.basename(source))
                        file_count += 1  # Count as single directory entry

            output_size = os.path.getsize(output)
            return self._success(
                data={"output": output, "size": output_size, "file_count": file_count},
                message=f"Created 7z archive: {os.path.basename(output)} ({format_size(output_size)})",
            )
        except ImportError:
            return self._error("py7zr not installed — cannot create 7z archives. Use 'zip' format instead.")
