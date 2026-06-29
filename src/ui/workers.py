"""Workers — QThread wrappers bridging UI ↔ Orchestrator with progress reporting."""

from __future__ import annotations

from PySide6.QtCore import QThread, Signal

from src.core.orchestrator import Orchestrator
from src.core.result_aggregator import AggregatedResponse


class MessageWorker(QThread):
    """Processes a user message on a background thread with progress updates."""

    finished = Signal(object)  # AggregatedResponse
    progress = Signal(str, str)  # (step_title, detail)
    error = Signal(str)

    def __init__(self, orchestrator: Orchestrator, message: str, parent=None):
        super().__init__(parent)
        self._orchestrator = orchestrator
        self._message = message

    def run(self) -> None:
        try:
            response = self._orchestrator.process_message(
                self._message,
                progress_callback=self._emit_progress,
            )
            self.finished.emit(response)
        except Exception as e:
            self.error.emit(str(e))

    def _emit_progress(self, step: str, detail: str) -> None:
        self.progress.emit(step, detail)


class ScanWorker(QThread):
    """Runs a drive scan on a background thread with progress updates."""

    finished = Signal(object)  # AggregatedResponse
    progress = Signal(str, str)  # (step_title, detail)
    error = Signal(str)

    def __init__(
        self, orchestrator: Orchestrator, paths: list[str] | None = None, parent=None
    ):
        super().__init__(parent)
        self._orchestrator = orchestrator
        self._paths = paths

    def run(self) -> None:
        try:
            response = self._orchestrator.scan_drives(
                self._paths,
                progress_callback=self._emit_progress,
            )
            self.finished.emit(response)
        except Exception as e:
            self.error.emit(str(e))

    def _emit_progress(self, step: str, detail: str) -> None:
        self.progress.emit(step, detail)


class ConfirmWorker(QThread):
    """Executes a confirmed action on a background thread."""

    finished = Signal(object)  # AggregatedResponse
    progress = Signal(str, str)
    error = Signal(str)

    def __init__(self, orchestrator: Orchestrator, request_id: str, parent=None):
        super().__init__(parent)
        self._orchestrator = orchestrator
        self._request_id = request_id

    def run(self) -> None:
        try:
            self.progress.emit("Executing confirmed actions", "Processing...")
            response = self._orchestrator.confirm_action(self._request_id)
            self.finished.emit(response)
        except Exception as e:
            self.error.emit(str(e))
