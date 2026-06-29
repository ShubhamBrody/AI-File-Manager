"""Confirmation Dialog — Modal dialog for approving destructive operations."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QPushButton,
    QVBoxLayout,
)

from src.agents.base_agent import PendingAction


class ConfirmationDialog(QDialog):
    """Modal dialog showing pending actions for user approval."""

    def __init__(
        self,
        actions: list[PendingAction],
        description: str = "",
        parent=None,
    ):
        super().__init__(parent)
        self.setObjectName("confirmDialog")
        self.setWindowTitle("Confirm Action")
        self.setMinimumWidth(500)
        self.setMinimumHeight(350)
        self._actions = actions
        self._setup_ui(description)

    def _setup_ui(self, description: str) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)

        # Title
        title = QLabel("⚠ Confirm Operation")
        title.setObjectName("confirmTitle")
        layout.addWidget(title)

        # Description
        if description:
            desc_label = QLabel(description)
            desc_label.setObjectName("confirmText")
            desc_label.setWordWrap(True)
            layout.addWidget(desc_label)

        # Summary
        summary = QLabel(
            f"The following <b>{len(self._actions)}</b> action(s) will be performed:"
        )
        summary.setObjectName("confirmText")
        layout.addWidget(summary)

        # Action list
        action_list = QListWidget()
        action_list.setObjectName("actionList")
        for action in self._actions:
            reversible = "↩" if action.reversible else "⚠"
            item_text = f"{reversible} {action.description}"
            if action.estimated_impact:
                item_text += f"  ({action.estimated_impact})"
            action_list.addItem(item_text)
        layout.addWidget(action_list)

        # Warning for irreversible actions
        irreversible = [a for a in self._actions if not a.reversible]
        if irreversible:
            warn = QLabel(f"⚠ {len(irreversible)} action(s) cannot be undone!")
            warn.setStyleSheet("color: #f38ba8; font-weight: bold; font-size: 13px;")
            layout.addWidget(warn)

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setObjectName("confirmNo")
        cancel_btn.clicked.connect(self.reject)

        confirm_btn = QPushButton("Confirm")
        confirm_btn.setObjectName("confirmYes")
        confirm_btn.clicked.connect(self.accept)

        btn_layout.addWidget(cancel_btn)
        btn_layout.addWidget(confirm_btn)
        layout.addLayout(btn_layout)

    @staticmethod
    def ask(
        actions: list[PendingAction], description: str = "", parent=None
    ) -> bool:
        """Show the dialog and return True if confirmed."""
        dialog = ConfirmationDialog(actions, description, parent)
        return dialog.exec() == QDialog.DialogCode.Accepted
