"""Task Planner — Converts parsed intents into executable agent task DAGs."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from src.agents.base_agent import AgentTask
from src.constants.agent_types import AgentType, INTENT_AGENT_MAP, UserIntent


@dataclass
class TaskStep:
    """A single step in a task plan."""

    step_id: int
    agent_type: AgentType
    task: AgentTask
    depends_on: list[int] = field(default_factory=list)
    parallelizable: bool = True


@dataclass
class TaskPlan:
    """A plan consisting of ordered/parallel steps."""

    steps: list[TaskStep]
    intent: str
    mode: str
    description: str = ""

    @property
    def is_multi_step(self) -> bool:
        return len(self.steps) > 1


class TaskPlanner:
    """Converts parsed intents into task plans (DAGs of agent tasks)."""

    def plan(self, parsed_intent: dict[str, Any]) -> TaskPlan | None:
        """Create a task plan from a parsed intent.

        Args:
            parsed_intent: Output from IntentParser.parse()

        Returns:
            TaskPlan or None if intent is not actionable.
        """
        intent_str = parsed_intent.get("intent", "unclear")
        mode = parsed_intent.get("mode", "ask")
        entities = parsed_intent.get("entities", {})

        # Handle meta intents
        if intent_str in {"greeting", "help", "unclear"}:
            return None

        # Look up the intent enum
        try:
            intent = UserIntent(intent_str)
        except ValueError:
            return None

        # Get the agent pipeline for this intent
        agent_types = INTENT_AGENT_MAP.get(intent, [])
        if not agent_types:
            return None

        # Build the task for each agent in the pipeline
        steps: list[TaskStep] = []
        for idx, agent_type in enumerate(agent_types):
            task = AgentTask(
                intent=intent_str,
                params=dict(entities),
                target_paths=self._extract_paths(entities),
                options={},
            )

            step = TaskStep(
                step_id=idx,
                agent_type=agent_type,
                task=task,
                depends_on=[idx - 1] if idx > 0 else [],
                parallelizable=(idx == 0),  # First step runs immediately, rest are sequential
            )
            steps.append(step)

        return TaskPlan(
            steps=steps,
            intent=intent_str,
            mode=mode,
            description=f"{mode.upper()} mode: {intent_str} ({len(steps)} steps)",
        )

    def _extract_paths(self, entities: dict[str, Any]) -> list[str]:
        """Extract file/folder paths from entities."""
        paths: list[str] = []
        if entities.get("path"):
            paths.append(entities["path"])
        if entities.get("drive"):
            paths.append(entities["drive"])
        return paths
