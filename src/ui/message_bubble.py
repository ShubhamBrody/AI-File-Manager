"""Message Bubble — Rich chat message display with avatars and timestamps."""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout


_AVATAR_STYLE_AI = (
    "background-color: #89b4fa; color: #1e1e2e; font-size: 13px; font-weight: bold;"
    "border-radius: 18px; min-width: 36px; max-width: 36px; min-height: 36px; max-height: 36px;"
)
_AVATAR_STYLE_USER = (
    "background-color: #a6e3a1; color: #1e1e2e; font-size: 13px; font-weight: bold;"
    "border-radius: 18px; min-width: 36px; max-width: 36px; min-height: 36px; max-height: 36px;"
)


class MessageBubble(QFrame):
    """A chat message bubble widget with avatar, role header, and timestamp."""

    def __init__(self, text: str, role: str = "assistant", parent=None):
        super().__init__(parent)
        self.role = role
        self._setup_ui(text)

    def _setup_ui(self, text: str) -> None:
        if self.role == "user":
            self.setObjectName("userBubble")
        elif self.role == "assistant":
            self.setObjectName("assistantBubble")
        else:
            self.setObjectName("systemBubble")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)

        if self.role != "system":
            # Header row: role name + timestamp
            header = QHBoxLayout()
            header.setSpacing(8)
            role_label = QLabel("You" if self.role == "user" else "AI File Manager")
            role_label.setObjectName("bubbleRole")
            role_label.setStyleSheet(
                "font-size: 11px; font-weight: bold; color: #89b4fa; background: transparent; padding: 0;"
                if self.role == "assistant"
                else "font-size: 11px; font-weight: bold; color: #a6e3a1; background: transparent; padding: 0;"
            )
            header.addWidget(role_label)

            ts = QLabel(datetime.now().strftime("%I:%M %p"))
            ts.setStyleSheet("font-size: 10px; color: #585b70; background: transparent; padding: 0;")
            header.addWidget(ts)
            header.addStretch()
            layout.addLayout(header)

        # Message text
        msg_label = QLabel(text)
        msg_label.setWordWrap(True)
        msg_label.setTextFormat(Qt.TextFormat.RichText)
        msg_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
            | Qt.TextInteractionFlag.LinksAccessibleByMouse
        )
        msg_label.setOpenExternalLinks(True)
        msg_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        layout.addWidget(msg_label)


def create_message_row(text: str, role: str, parent=None) -> QHBoxLayout:
    """Create a message row with avatar + bubble, properly aligned."""
    row = QHBoxLayout()
    row.setContentsMargins(0, 4, 0, 4)
    row.setSpacing(10)

    bubble = MessageBubble(text, role, parent)
    bubble.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)

    if role == "user":
        row.addStretch(2)
        row.addWidget(bubble, 5)
        avatar = QLabel("U")
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        avatar.setStyleSheet(_AVATAR_STYLE_USER)
        row.addWidget(avatar, 0, Qt.AlignmentFlag.AlignTop)

    elif role == "assistant":
        avatar = QLabel("AI")
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        avatar.setStyleSheet(_AVATAR_STYLE_AI)
        row.addWidget(avatar, 0, Qt.AlignmentFlag.AlignTop)
        row.addWidget(bubble, 5)
        row.addStretch(2)

    else:
        row.addStretch(1)
        row.addWidget(bubble, 6)
        row.addStretch(1)

    return row
