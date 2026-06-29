"""Agent Router — Executes task plans, dispatching to agents with parallelism."""

from __future__ import annotations

from typing import Any

from loguru import logger

from src.agents.agent_registry import AgentRegistry
from src.agents.base_agent import AgentResult, AgentTask
from src.core.task_planner import TaskPlan, TaskStep
from src.core.thread_pool import ThreadPoolManager


class AgentRouter:
    """Execute task plans by dispatching to registered agents."""

    def __init__(self, registry: AgentRegistry, thread_pool: ThreadPoolManager):
        self.registry = registry
        self.thread_pool = thread_pool

    def execute(self, plan: TaskPlan) -> list[AgentResult]:
        """Execute all steps in a task plan, respecting dependencies.

        Returns list of AgentResults from each step.
        """
        results: list[AgentResult] = []
        completed_steps: dict[int, AgentResult] = {}

        # Group steps by dependency level
        remaining = list(plan.steps)

        while remaining:
            # Find steps whose dependencies are all met
            ready = [
                step for step in remaining
                if all(dep in completed_steps for dep in step.depends_on)
            ]

            if not ready:
                logger.error("Deadlock detected in task plan: no ready steps but {} remaining", len(remaining))
                break

            # Execute ready steps (parallel if possible)
            if len(ready) == 1:
                result = self._execute_step(ready[0], completed_steps)
                results.append(result)
                completed_steps[ready[0].step_id] = result
                remaining.remove(ready[0])
            else:
                # Parallel execution
                step_results = self.thread_pool.map_parallel(
                    lambda s: self._execute_step(s, completed_steps),
                    ready,
                )
                for step, result in zip(ready, step_results):
                    results.append(result)
                    completed_steps[step.step_id] = result
                    remaining.remove(step)

            # If any step failed, stop execution (unless it's an analysis step)
            last_result = results[-1]
            if not last_result.success and plan.mode == "perform":
                logger.warning("Step failed, aborting plan: {}", last_result.error)
                break

        return results

    def _execute_step(
        self, step: TaskStep, prior_results: dict[int, AgentResult]
    ) -> AgentResult:
        """Execute a single task step."""
        agent = self.registry.get_by_type(step.agent_type)
        if not agent:
            return AgentResult(
                success=False,
                agent_name=step.agent_type.value,
                error=f"Agent not found: {step.agent_type.value}",
            )

        # Pass prior results into the task
        if step.depends_on:
            for dep_id in step.depends_on:
                if dep_id in prior_results:
                    dep_result = prior_results[dep_id]
                    step.task.depends_on_results[str(dep_id)] = dep_result.data

        logger.info("Executing agent: {} (step {})", agent.name, step.step_id)

        try:
            result = agent.execute(step.task)
            logger.info("Agent {} completed: success={}", agent.name, result.success)
            return result
        except Exception as e:
            logger.error("Agent {} crashed: {}", agent.name, e)
            return AgentResult(
                success=False,
                agent_name=agent.name,
                error=f"Agent execution error: {e}",
            )
