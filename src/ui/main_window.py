"""Main Window — Top-level application window composing all UI elements."""

from __future__ import annotations

import re
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QHBoxLayout,
    QMainWindow,
    QWidget,
)

from src.core.orchestrator import Orchestrator
from src.core.result_aggregator import AggregatedResponse
from src.ui.chat_widget import ChatWidget
from src.ui.confirmation_dialog import ConfirmationDialog
from src.ui.sidebar_widget import SidebarWidget
from src.ui.workers import ConfirmWorker, MessageWorker, ScanWorker


_WELCOME = (
    "Welcome! I'm your **AI File Manager** — your intelligent assistant "
    "for exploring, organizing, and managing files across all your drives.\n\n"
    "**Here's what I can do:**\n\n"
    "- **Ask** — *How many movies do I have?*, *What's using space on D:?*\n"
    "- **Find** — *Search for .pdf files*, *Find duplicates*, *Show idle files*\n"
    "- **Organize** — *Organize my Downloads*, *Clean up junk*, *Archive files*\n\n"
    "**Get started:** Click a quick action on the left, or just type below.\n"
    "Type **help** for the full command list."
)


class MainWindow(QMainWindow):
    """Main application window."""

    def __init__(self, orchestrator: Orchestrator, parent=None):
        super().__init__(parent)
        self.orchestrator = orchestrator
        self._current_worker = None
        self._pending_confirm_id: str | None = None
        self._setup_window()
        self._setup_ui()
        self._connect_signals()
        self._load_theme()
        self._check_llm_status()

    def _setup_window(self) -> None:
        self.setWindowTitle("AI File Manager")
        self.setMinimumSize(960, 640)
        self.resize(1280, 800)

        # Set window icon from SVG
        icon_path = Path(__file__).resolve().parents[2] / "assets" / "logo.svg"
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))

    def _setup_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)

        h_layout = QHBoxLayout(central)
        h_layout.setContentsMargins(0, 0, 0, 0)
        h_layout.setSpacing(0)

        # Sidebar
        self.sidebar = SidebarWidget()
        h_layout.addWidget(self.sidebar)

        # Chat
        self.chat = ChatWidget()
        h_layout.addWidget(self.chat, 1)

        # Welcome message
        self.chat.add_message(_WELCOME, "assistant")

    def _connect_signals(self) -> None:
        self.chat.message_sent.connect(self._on_message)
        self.sidebar.quick_action.connect(self._on_quick_action)

    def _load_theme(self) -> None:
        qss_path = Path(__file__).parent / "dark_theme.qss"
        if qss_path.exists():
            self.setStyleSheet(qss_path.read_text(encoding="utf-8"))

    def _check_llm_status(self) -> None:
        """Check Ollama connectivity and update sidebar."""
        llm = self.orchestrator.llm
        if llm and llm.is_available():
            models = llm.list_models()
            model_name = models[0] if models else "Connected"
            self.sidebar.set_llm_status(True, model_name)
        else:
            self.sidebar.set_llm_status(False)

        # Update file count and storage bars on startup
        self._update_stats()
        self._update_storage_bars()

    # ─── Message handling ─── #

    def _on_message(self, text: str) -> None:
        """Handle user message from the chat input."""
        # Confirmation replies
        if self._pending_confirm_id and text.lower() in {"yes", "y", "confirm"}:
            self._execute_confirmed(self._pending_confirm_id)
            self._pending_confirm_id = None
            return
        if self._pending_confirm_id and text.lower() in {"no", "n", "cancel"}:
            self.orchestrator.reject_action(self._pending_confirm_id)
            self.chat.add_message("Operation cancelled.", "assistant")
            self._pending_confirm_id = None
            return

        # Scan commands
        lower = text.lower().strip()
        if lower in {"scan", "scan all", "scan all drives", "scan drives"}:
            self._start_scan()
            return

        # Normal processing
        self.chat.set_input_enabled(False)
        self.chat.show_typing()

        worker = MessageWorker(self.orchestrator, text)
        worker.finished.connect(self._on_response)
        worker.progress.connect(self._on_progress)
        worker.error.connect(self._on_error)
        worker.finished.connect(worker.deleteLater)
        worker.error.connect(worker.deleteLater)
        self._current_worker = worker
        worker.start()

    def _on_quick_action(self, command: str) -> None:
        self.chat.add_message(command, "user")
        self._on_message(command)

    def _on_response(self, response: AggregatedResponse) -> None:
        self.chat.remove_typing()
        self.chat.set_input_enabled(True)
        self.chat.add_message(response.message, "assistant")

        if response.needs_confirmation:
            match = re.search(r'confirm_\d+_\d+', response.message)
            if match:
                self._pending_confirm_id = match.group()

            confirmed = ConfirmationDialog.ask(
                response.pending_actions,
                description="Review the actions below before confirming.",
                parent=self,
            )
            if confirmed and self._pending_confirm_id:
                self._execute_confirmed(self._pending_confirm_id)
                self._pending_confirm_id = None
            elif self._pending_confirm_id:
                self.orchestrator.reject_action(self._pending_confirm_id)
                self.chat.add_message("Operation cancelled.", "assistant")
                self._pending_confirm_id = None

        self._update_stats()

    def _on_progress(self, step: str, detail: str) -> None:
        """Update the thinking panel with a new processing step."""
        self.chat.update_thinking(step, detail)

    def _on_error(self, error_msg: str) -> None:
        self.chat.remove_typing()
        self.chat.set_input_enabled(True)
        self.chat.add_message(f"**Error:** {error_msg}", "system")

    # ─── Scanning ─── #

    def _start_scan(self, paths: list[str] | None = None) -> None:
        self.chat.add_message("Starting drive scan... This may take a moment.", "system")
        self.chat.set_input_enabled(False)
        self.chat.show_typing()

        worker = ScanWorker(self.orchestrator, paths)
        worker.finished.connect(self._on_scan_complete)
        worker.progress.connect(self._on_progress)
        worker.error.connect(self._on_error)
        worker.finished.connect(worker.deleteLater)
        worker.error.connect(worker.deleteLater)
        self._current_worker = worker
        worker.start()

    def _on_scan_complete(self, response: AggregatedResponse) -> None:
        self.chat.remove_typing()
        self.chat.set_input_enabled(True)
        self.chat.add_message(response.message, "assistant")
        self._update_stats()
        self._update_storage_bars()

    # ─── Confirmation ─── #

    def _execute_confirmed(self, request_id: str) -> None:
        self.chat.set_input_enabled(False)
        self.chat.show_typing()

        worker = ConfirmWorker(self.orchestrator, request_id)
        worker.finished.connect(self._on_response)
        worker.progress.connect(self._on_progress)
        worker.error.connect(self._on_error)
        worker.finished.connect(worker.deleteLater)
        worker.error.connect(worker.deleteLater)
        self._current_worker = worker
        worker.start()

    # ─── Helpers ─── #

    def _update_stats(self) -> None:
        stats = self.orchestrator.file_index.get_total_stats()
        self.sidebar.set_file_count(stats.get("file_count", 0))

    def _update_storage_bars(self) -> None:
        """Populate sidebar storage bars from drive_utils."""
        try:
            from src.utils.drive_utils import discover_drives

            drives = discover_drives()
            drive_data = []
            for d in drives:
                drive_data.append({
                    "letter": d.letter,
                    "label": d.label or "Local Disk",
                    "total_gb": d.total / (1024 ** 3),
                    "used_gb": d.used / (1024 ** 3),
                    "percent": d.percent_used,
                })
            self.sidebar.update_storage(drive_data)
        except Exception:
            pass
