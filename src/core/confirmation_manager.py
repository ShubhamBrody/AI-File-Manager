"""Confirmation Manager — Queues destructive operations for user approval."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

from loguru import logger

from src.agents.base_agent import PendingAction


@dataclass
class ConfirmationRequest:
    """A batch of pending actions awaiting user confirmation."""

    request_id: str
    actions: list[PendingAction]
    created_at: float = field(default_factory=time.time)
    description: str = ""
    total_impact: str = ""

    @property
    def action_count(self) -> int:
        return len(self.actions)


class ConfirmationManager:
    """Manages pending destructive operations requiring user approval."""

    def __init__(self) -> None:
        self._pending: dict[str, ConfirmationRequest] = {}
        self._counter = 0

    def queue(
        self,
        actions: list[PendingAction],
        description: str = "",
    ) -> ConfirmationRequest:
        """Queue a batch of actions for confirmation.

        Returns a ConfirmationRequest with a unique ID.
        """
        self._counter += 1
        request_id = f"confirm_{self._counter}_{int(time.time())}"

        request = ConfirmationRequest(
            request_id=request_id,
            actions=actions,
            description=description,
        )

        self._pending[request_id] = request
        logger.info(
            "Queued confirmation {}: {} actions", request_id, len(actions)
        )
        return request

    def get_pending(self, request_id: str) -> ConfirmationRequest | None:
        """Get a pending confirmation request."""
        return self._pending.get(request_id)

    def confirm(self, request_id: str) -> list[PendingAction] | None:
        """Confirm and return actions to execute. Removes from pending."""
        request = self._pending.pop(request_id, None)
        if request:
            logger.info("Confirmed request {}: {} actions", request_id, len(request.actions))
            return request.actions
        return None

    def reject(self, request_id: str) -> bool:
        """Reject and discard a confirmation request."""
        request = self._pending.pop(request_id, None)
        if request:
            logger.info("Rejected request {}", request_id)
            return True
        return False

    def list_pending(self) -> list[ConfirmationRequest]:
        """List all pending confirmation requests."""
        return list(self._pending.values())

    def clear_all(self) -> int:
        """Clear all pending requests. Returns count cleared."""
        count = len(self._pending)
        self._pending.clear()
        return count
