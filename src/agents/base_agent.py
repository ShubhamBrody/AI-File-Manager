"""Base agent abstract class and shared data structures."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from src.constants.agent_types import AgentMode, AgentType


class ActionSafety(str, Enum):
    SAFE = "safe"
    CAUTION = "caution"
    UNSAFE = "unsafe"


@dataclass
class AgentTask:
    """A unit of work dispatched to an agent."""

    intent: str
    params: dict[str, Any] = field(default_factory=dict)
    target_paths: list[str] = field(default_factory=list)
    options: dict[str, Any] = field(default_factory=dict)
    depends_on_results: dict[str, Any] = field(default_factory=dict)


@dataclass
class PendingAction:
    """A destructive action awaiting user confirmation."""

    action_type: str  # "delete", "move", "rename", etc.
    target_path: str
    description: str
    details: dict[str, Any] = field(default_factory=dict)
    reversible: bool = True
    estimated_impact: str = ""  # e.g., "Frees 2.5 GB"


@dataclass
class AgentResult:
    """Result returned by an agent after execution."""

    success: bool
    agent_name: str
    data: Any = None
    message: str = ""
    actions_taken: list[str] = field(default_factory=list)
    pending_actions: list[PendingAction] = field(default_factory=list)
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "success": self.success,
            "agent_name": self.agent_name,
            "data": self.data,
            "message": self.message,
            "actions_taken": self.actions_taken,
            "pending_actions": [
                {
                    "action_type": pa.action_type,
                    "target_path": pa.target_path,
                    "description": pa.description,
                    "reversible": pa.reversible,
                    "estimated_impact": pa.estimated_impact,
                }
                for pa in self.pending_actions
            ],
            "error": self.error,
        }


class BaseAgent(ABC):
    """Abstract base class for all sub-agents.

    Every agent has access to shared services injected via set_services().
    """

    name: str = "base"
    description: str = "Base agent"
    agent_type: AgentType = AgentType.SCANNER
    mode: AgentMode = AgentMode.ASK
    requires_confirmation: bool = False

    def __init__(self) -> None:
        self.llm = None       # OllamaClient — injected
        self.db = None        # Database — injected
        self.file_index = None  # FileIndex — injected
        self.scan_cache = None  # ScanCache — injected
        self.thread_pool = None  # ThreadPoolManager — injected

    def set_services(
        self,
        llm: Any = None,
        db: Any = None,
        file_index: Any = None,
        scan_cache: Any = None,
        thread_pool: Any = None,
    ) -> None:
        """Inject shared services after construction."""
        if llm is not None:
            self.llm = llm
        if db is not None:
            self.db = db
        if file_index is not None:
            self.file_index = file_index
        if scan_cache is not None:
            self.scan_cache = scan_cache
        if thread_pool is not None:
            self.thread_pool = thread_pool

    @abstractmethod
    def execute(self, task: AgentTask) -> AgentResult:
        """Execute the agent's task and return a result.

        Subclasses must implement this method.
        """
        ...

    def _success(self, data: Any = None, message: str = "") -> AgentResult:
        """Helper to create a successful result."""
        return AgentResult(
            success=True,
            agent_name=self.name,
            data=data,
            message=message,
        )

    def _error(self, error: str, data: Any = None) -> AgentResult:
        """Helper to create an error result."""
        return AgentResult(
            success=False,
            agent_name=self.name,
            data=data,
            error=error,
        )

    def _needs_confirmation(
        self, pending: list[PendingAction], message: str = ""
    ) -> AgentResult:
        """Helper to create a result that requires user confirmation."""
        return AgentResult(
            success=True,
            agent_name=self.name,
            message=message,
            pending_actions=pending,
        )
