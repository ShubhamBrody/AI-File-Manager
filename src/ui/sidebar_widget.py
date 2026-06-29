"""Sidebar Widget — Rich sidebar with logo, storage bars, status, and quick actions."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtSvgWidgets import QSvgWidget
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)


QUICK_ACTIONS_ASK = [
    ("\U0001F50D  Scan all drives", "scan all drives"),
    ("\U0001F4BF  Show my drives", "list drives"),
    ("\U0001F4CA  Space breakdown", "space breakdown by category"),
    ("\U0001F4CB  File statistics", "show file statistics"),
    ("\U0001F504  Find duplicates", "find duplicate files"),
    ("\U0001F4A4  Find idle files", "find files not used in 6 months"),
    ("\U0001F50E  Search files", "search for files"),
]

QUICK_ACTIONS_PERFORM = [
    ("\U0001F4C1  Organize Downloads", "organize my Downloads folder"),
    ("\U0001F9F9  Clean up junk", "clean up temp and junk files"),
    ("\U0001F4E6  Archive files", "archive my files"),
    ("\U0001F5C2\uFE0F  Create folders", "create folder structure"),
    ("\U0000270F\uFE0F  Rename files", "rename files"),
]


class SidebarWidget(QFrame):
    """Rich sidebar with logo, storage overview, status, and categorized quick actions."""

    quick_action = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("sidebar")
        self.setFixedWidth(280)
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # ── Logo + Title Header ──
        header = QWidget()
        header.setObjectName("sidebarHeader")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(16, 14, 16, 14)
        header_layout.setSpacing(12)

        # SVG Logo
        logo_path = Path(__file__).resolve().parents[2] / "assets" / "logo.svg"
        if logo_path.exists():
            logo = QSvgWidget(str(logo_path))
            logo.setFixedSize(40, 40)
            header_layout.addWidget(logo)
        else:
            logo_placeholder = QLabel("\U0001F4C2")
            logo_placeholder.setStyleSheet("font-size: 28px;")
            header_layout.addWidget(logo_placeholder)

        title_col = QVBoxLayout()
        title_col.setSpacing(0)
        title = QLabel("AI File Manager")
        title.setObjectName("sidebarTitle")
        subtitle = QLabel("Intelligent file assistant")
        subtitle.setObjectName("sidebarSubtitle")
        title_col.addWidget(title)
        title_col.addWidget(subtitle)
        header_layout.addLayout(title_col, 1)

        layout.addWidget(header)
        layout.addWidget(self._separator())

        # Scrollable body
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")

        body = QWidget()
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(0)

        # ── Status Section ──
        status_section = self._create_section("STATUS")
        status_layout = status_section.layout()

        # LLM
        self.llm_row = self._status_row("\U0001F916", "LLM Engine", "Checking...")
        status_layout.addWidget(self.llm_row)

        # Database
        self.db_row = self._status_row("\U0001F5C4\uFE0F", "Database", "Ready", ok=True)
        status_layout.addWidget(self.db_row)

        # Indexed
        self.index_row = self._status_row("\U0001F4C4", "Files Indexed", "0")
        status_layout.addWidget(self.index_row)

        body_layout.addWidget(status_section)
        body_layout.addWidget(self._separator())

        # ── Storage Overview ──
        storage_section = self._create_section("STORAGE")
        self.storage_layout = storage_section.layout()
        self.storage_placeholder = QLabel("  Scan drives to see storage info")
        self.storage_placeholder.setStyleSheet("color: #585b70; font-size: 11px; padding: 4px 0;")
        self.storage_layout.addWidget(self.storage_placeholder)
        body_layout.addWidget(storage_section)
        body_layout.addWidget(self._separator())

        # ── Ask Quick Actions ──
        ask_section = self._create_section("EXPLORE & ANALYZE")
        ask_layout = ask_section.layout()
        for label, cmd in QUICK_ACTIONS_ASK:
            btn = QPushButton(label)
            btn.setObjectName("quickAction")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda checked, c=cmd: self.quick_action.emit(c))
            ask_layout.addWidget(btn)

        body_layout.addWidget(ask_section)
        body_layout.addWidget(self._separator())

        # ── Perform Quick Actions ──
        perform_section = self._create_section("MANAGE & ORGANIZE")
        perf_layout = perform_section.layout()
        for label, cmd in QUICK_ACTIONS_PERFORM:
            btn = QPushButton(label)
            btn.setObjectName("quickActionPerform")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda checked, c=cmd: self.quick_action.emit(c))
            perf_layout.addWidget(btn)

        body_layout.addWidget(perform_section)
        body_layout.addStretch()

        scroll.setWidget(body)
        layout.addWidget(scroll, 1)

        # ── Footer ──
        footer = QWidget()
        footer.setObjectName("sidebarFooter")
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(16, 8, 16, 10)

        ver = QLabel("v1.0.0")
        ver.setStyleSheet("color: #45475a; font-size: 10px;")
        footer_layout.addWidget(ver)
        footer_layout.addStretch()

        kbd = QLabel("Enter ↵ to send  |  Shift+Enter for newline")
        kbd.setStyleSheet("color: #45475a; font-size: 9px;")
        footer_layout.addWidget(kbd)

        layout.addWidget(self._separator())
        layout.addWidget(footer)

    # ── Public API ──

    def set_llm_status(self, connected: bool, model: str = "") -> None:
        dot = self.llm_row.findChild(QLabel, "statusDot")
        val = self.llm_row.findChild(QLabel, "statusValue")
        if connected:
            dot.setStyleSheet("color: #a6e3a1; font-size: 8px; background: transparent;")
            dot.setText("\u25CF")
            val.setText(model if model else "Connected")
            val.setStyleSheet("color: #a6e3a1; font-size: 11px; background: transparent; padding: 0;")
        else:
            dot.setStyleSheet("color: #f38ba8; font-size: 8px; background: transparent;")
            dot.setText("\u25CF")
            val.setText("Offline (keyword mode)")
            val.setStyleSheet("color: #f38ba8; font-size: 11px; background: transparent; padding: 0;")

    def set_file_count(self, count: int) -> None:
        val = self.index_row.findChild(QLabel, "statusValue")
        val.setText(f"{count:,}")

    def update_storage(self, drives: list[dict]) -> None:
        """Update storage bars. Each dict: {letter, label, total_gb, used_gb, percent}."""
        if self.storage_placeholder:
            self.storage_placeholder.setVisible(False)

        # Remove old bars
        for i in reversed(range(self.storage_layout.count())):
            w = self.storage_layout.itemAt(i).widget()
            if w and w.objectName() == "driveBar":
                w.deleteLater()

        for d in drives:
            bar_widget = QWidget()
            bar_widget.setObjectName("driveBar")
            bl = QVBoxLayout(bar_widget)
            bl.setContentsMargins(0, 4, 0, 4)
            bl.setSpacing(3)

            row = QHBoxLayout()
            lbl = QLabel(f"\U0001F4BF {d.get('letter', '?')}  {d.get('label', 'Drive')}")
            lbl.setStyleSheet("color: #cdd6f4; font-size: 11px; font-weight: bold; background: transparent;")
            row.addWidget(lbl)
            row.addStretch()
            size_lbl = QLabel(f"{d.get('used_gb', 0):.0f} / {d.get('total_gb', 0):.0f} GB")
            size_lbl.setStyleSheet("color: #6c7086; font-size: 10px; background: transparent;")
            row.addWidget(size_lbl)
            bl.addLayout(row)

            bar = QProgressBar()
            bar.setObjectName("storageBar")
            bar.setRange(0, 100)
            bar.setValue(int(d.get("percent", 0)))
            bar.setTextVisible(False)
            bar.setFixedHeight(6)
            bl.addWidget(bar)

            self.storage_layout.addWidget(bar_widget)

    # ── Helpers ──

    def _create_section(self, title: str) -> QWidget:
        section = QWidget()
        layout = QVBoxLayout(section)
        layout.setContentsMargins(16, 10, 16, 10)
        layout.setSpacing(6)

        header = QLabel(title)
        header.setObjectName("sectionHeader")
        layout.addWidget(header)

        return section

    def _status_row(self, icon: str, label: str, value: str, ok: bool = False) -> QWidget:
        row = QWidget()
        row.setObjectName("statusRow")
        rl = QHBoxLayout(row)
        rl.setContentsMargins(0, 3, 0, 3)
        rl.setSpacing(8)

        ico = QLabel(icon)
        ico.setStyleSheet("font-size: 14px; background: transparent;")
        rl.addWidget(ico)

        lbl = QLabel(label)
        lbl.setStyleSheet("color: #a6adc8; font-size: 11px; background: transparent; padding: 0;")
        rl.addWidget(lbl)
        rl.addStretch()

        dot = QLabel("\u25CF")
        dot.setObjectName("statusDot")
        dot.setStyleSheet(
            "color: #a6e3a1; font-size: 8px; background: transparent;"
            if ok else "color: #fab387; font-size: 8px; background: transparent;"
        )
        rl.addWidget(dot)

        val = QLabel(value)
        val.setObjectName("statusValue")
        val.setStyleSheet(
            "color: #a6e3a1; font-size: 11px; background: transparent; padding: 0;"
            if ok else "color: #fab387; font-size: 11px; background: transparent; padding: 0;"
        )
        rl.addWidget(val)

        return row

    def _separator(self) -> QFrame:
        line = QFrame()
        line.setObjectName("sidebarSeparator")
        line.setFrameShape(QFrame.Shape.HLine)
        line.setFixedHeight(1)
        return line
