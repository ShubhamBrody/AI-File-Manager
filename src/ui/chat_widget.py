"""Chat Widget — Full chat area with header bar, scrollable history, typing animation, and input."""

from __future__ import annotations

import re

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from src.ui.message_bubble import create_message_row


class ThinkingPanel(QFrame):
    """Rich multi-step thinking/progress panel showing processing stages."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("thinkingPanel")
        self._steps: list[dict] = []  # {label, detail, status: "done"|"active"|"pending"}
        self._dots = 0

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 10, 12, 10)
        main_layout.setSpacing(6)

        # Header row
        header = QHBoxLayout()
        header.setSpacing(8)

        ai_avatar = QLabel("AI")
        ai_avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ai_avatar.setStyleSheet(
            "background-color: #89b4fa; color: #1e1e2e; font-size: 10px; font-weight: bold;"
            "border-radius: 12px; min-width: 24px; max-width: 24px; min-height: 24px; max-height: 24px;"
        )
        header.addWidget(ai_avatar)

        self._header_label = QLabel("Thinking")
        self._header_label.setStyleSheet(
            "color: #89b4fa; font-size: 12px; font-weight: bold; background: transparent;"
        )
        header.addWidget(self._header_label)
        header.addStretch()

        self._elapsed_label = QLabel("")
        self._elapsed_label.setStyleSheet("color: #45475a; font-size: 10px; background: transparent;")
        header.addWidget(self._elapsed_label)

        main_layout.addLayout(header)

        # Steps container
        self._steps_widget = QWidget()
        self._steps_layout = QVBoxLayout(self._steps_widget)
        self._steps_layout.setContentsMargins(32, 0, 0, 0)  # Indented under avatar
        self._steps_layout.setSpacing(3)
        main_layout.addWidget(self._steps_widget)

        # Animation timer
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(400)
        self._elapsed_seconds = 0
        self._tick_count = 0

    def add_step(self, label: str, detail: str = "") -> None:
        """Add or update a processing step. The last step becomes active, prior are done."""
        # Mark all existing as done
        for s in self._steps:
            s["status"] = "done"

        self._steps.append({"label": label, "detail": detail, "status": "active"})
        self._rebuild_steps()

    def _rebuild_steps(self) -> None:
        """Rebuild the step labels from current state."""
        # Clear old
        while self._steps_layout.count():
            child = self._steps_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        for step in self._steps:
            row = QHBoxLayout()
            row.setSpacing(6)
            row.setContentsMargins(0, 0, 0, 0)

            if step["status"] == "done":
                icon = QLabel("\u2713")
                icon.setStyleSheet("color: #a6e3a1; font-size: 12px; font-weight: bold; background: transparent;")
                lbl_color = "#6c7086"
            else:
                icon = QLabel("\u25CB")
                icon.setStyleSheet("color: #89b4fa; font-size: 10px; background: transparent;")
                lbl_color = "#cdd6f4"

            icon.setFixedWidth(16)
            row.addWidget(icon)

            text = step["label"]
            if step["detail"] and step["status"] == "active":
                text += f'  <span style="color:#585b70; font-size:11px;">{step["detail"]}</span>'

            lbl = QLabel(text)
            lbl.setTextFormat(Qt.TextFormat.RichText)
            lbl.setStyleSheet(f"color: {lbl_color}; font-size: 12px; background: transparent;")
            row.addWidget(lbl, 1)

            container = QWidget()
            container.setLayout(row)
            self._steps_layout.addWidget(container)

    def _tick(self) -> None:
        self._tick_count += 1
        # Update elapsed time every ~1s (timer fires every 400ms)
        if self._tick_count % 3 == 0:
            self._elapsed_seconds += 1
            if self._elapsed_seconds >= 2:
                self._elapsed_label.setText(f"{self._elapsed_seconds}s")

        # Animate the header dots
        self._dots = (self._dots + 1) % 4
        current = self._steps[-1]["label"] if self._steps else "Thinking"
        self._header_label.setText(current + "." * self._dots)


class ChatWidget(QWidget):
    """Full chat interface with header bar, scrollable message history, and rich input area."""

    message_sent = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._thinking_panel: ThinkingPanel | None = None
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # ── Header bar ──
        header = QFrame()
        header.setObjectName("chatHeader")
        header.setFixedHeight(52)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(20, 0, 20, 0)
        header_layout.setSpacing(10)

        header_icon = QLabel("\U0001F4AC")
        header_icon.setStyleSheet("font-size: 20px; background: transparent;")
        header_layout.addWidget(header_icon)

        header_title = QLabel("Chat")
        header_title.setObjectName("chatHeaderTitle")
        header_layout.addWidget(header_title)

        self.mode_label = QLabel("Ask anything about your files or tell me what to do")
        self.mode_label.setObjectName("chatHeaderHint")
        header_layout.addWidget(self.mode_label, 1)

        self.clear_btn = QPushButton("\U0001F5D1\uFE0F  Clear")
        self.clear_btn.setObjectName("clearButton")
        self.clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clear_btn.clicked.connect(self._clear_chat)
        header_layout.addWidget(self.clear_btn)

        layout.addWidget(header)

        # ── Separator ──
        sep = QFrame()
        sep.setObjectName("chatSep")
        sep.setFixedHeight(1)
        layout.addWidget(sep)

        # ── Chat history scroll area ──
        self.scroll_area = QScrollArea()
        self.scroll_area.setObjectName("chatScroll")
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)

        self.chat_container = QWidget()
        self.chat_container.setObjectName("chatContainer")
        self.chat_layout = QVBoxLayout(self.chat_container)
        self.chat_layout.setContentsMargins(24, 16, 24, 16)
        self.chat_layout.setSpacing(6)
        self.chat_layout.addStretch()

        self.scroll_area.setWidget(self.chat_container)
        layout.addWidget(self.scroll_area, 1)

        # ── Input area ──
        input_wrapper = QFrame()
        input_wrapper.setObjectName("inputWrapper")
        iw_layout = QVBoxLayout(input_wrapper)
        iw_layout.setContentsMargins(20, 12, 20, 16)
        iw_layout.setSpacing(8)

        # Suggestion chips
        chips_row = QHBoxLayout()
        chips_row.setSpacing(6)
        suggestions = [
            "How many movies?",
            "Show drives",
            "Find duplicates",
            "Organize Downloads",
        ]
        for text in suggestions:
            chip = QPushButton(text)
            chip.setObjectName("suggestionChip")
            chip.setCursor(Qt.CursorShape.PointingHandCursor)
            chip.clicked.connect(lambda checked, t=text: self._use_suggestion(t))
            chips_row.addWidget(chip)
        chips_row.addStretch()
        self.chips_container = QWidget()
        self.chips_container.setLayout(chips_row)
        iw_layout.addWidget(self.chips_container)

        # Input row
        input_row = QHBoxLayout()
        input_row.setSpacing(10)

        self.input_field = QTextEdit()
        self.input_field.setObjectName("chatInput")
        self.input_field.setPlaceholderText("Ask me anything about your files...")
        self.input_field.setMaximumHeight(70)
        self.input_field.setAcceptRichText(False)
        self.input_field.installEventFilter(self)

        self.send_button = QPushButton("\u27A4")
        self.send_button.setObjectName("sendButton")
        self.send_button.setToolTip("Send message (Enter)")
        self.send_button.clicked.connect(self._on_send)

        input_row.addWidget(self.input_field, 1)
        input_row.addWidget(self.send_button, 0, Qt.AlignmentFlag.AlignBottom)
        iw_layout.addLayout(input_row)

        layout.addWidget(input_wrapper)

    def eventFilter(self, obj, event):
        if obj is self.input_field and event.type() == event.Type.KeyPress:
            if event.key() == Qt.Key.Key_Return and not event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
                self._on_send()
                return True
        return super().eventFilter(obj, event)

    def _on_send(self) -> None:
        text = self.input_field.toPlainText().strip()
        if not text:
            return
        self.input_field.clear()
        self.chips_container.setVisible(False)  # Hide chips after first message
        self.add_message(text, "user")
        self.message_sent.emit(text)

    def _use_suggestion(self, text: str) -> None:
        self.input_field.setPlainText(text)
        self._on_send()

    def add_message(self, text: str, role: str = "assistant") -> None:
        html = self._markdown_to_html(text)
        row = create_message_row(html, role)
        self.chat_layout.insertLayout(self.chat_layout.count() - 1, row)
        self._scroll_to_bottom()

    def set_input_enabled(self, enabled: bool) -> None:
        self.input_field.setEnabled(enabled)
        self.send_button.setEnabled(enabled)

    def show_typing(self) -> None:
        if self._thinking_panel is None:
            self._thinking_panel = ThinkingPanel()
            self.chat_layout.insertWidget(self.chat_layout.count() - 1, self._thinking_panel)
            self._scroll_to_bottom()

    def update_thinking(self, step: str, detail: str = "") -> None:
        """Update the thinking panel with a new step."""
        if self._thinking_panel is not None:
            self._thinking_panel.add_step(step, detail)
            self._scroll_to_bottom()

    def remove_typing(self) -> None:
        if self._thinking_panel is not None:
            self.chat_layout.removeWidget(self._thinking_panel)
            self._thinking_panel.deleteLater()
            self._thinking_panel = None

    def _clear_chat(self) -> None:
        while self.chat_layout.count() > 1:
            item = self.chat_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                self._clear_layout(item.layout())
        self.chips_container.setVisible(True)

    def _clear_layout(self, layout):
        while layout.count():
            child = layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
            elif child.layout():
                self._clear_layout(child.layout())

    def _scroll_to_bottom(self) -> None:
        QTimer.singleShot(50, lambda: self.scroll_area.verticalScrollBar().setValue(
            self.scroll_area.verticalScrollBar().maximum()
        ))

    def _markdown_to_html(self, text: str) -> str:
        text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)
        text = re.sub(r'\*(.+?)\*', r'<i>\1</i>', text)
        text = re.sub(
            r'`(.+?)`',
            r'<code style="background:#45475a;padding:2px 6px;border-radius:4px;font-size:12px;">\1</code>',
            text,
        )
        text = re.sub(r'^\s*[-•]\s+', '&nbsp;&nbsp;&nbsp;\u2022 ', text, flags=re.MULTILINE)
        text = text.replace('\n', '<br>')
        return text
