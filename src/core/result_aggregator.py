"""Result Aggregator — Combines multi-agent results into user-friendly responses."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from loguru import logger

from src.agents.base_agent import AgentResult, PendingAction


class ResultAggregator:
    """Merges multiple AgentResults into a single coherent response."""

    def __init__(self, llm: Any = None):
        self.llm = llm
        self._summarize_prompt = self._load_summarize_prompt()

    def aggregate(
        self,
        results: list[AgentResult],
        user_message: str = "",
    ) -> AggregatedResponse:
        """Combine results from multiple agents into a single response.

        If an LLM is available, generates a natural-language answer addressing
        the user's question using the structured data from agent results.
        """
        if not results:
            return AggregatedResponse(
                message="I couldn't process your request. Please try again.",
                success=False,
            )

        # Collect all pending actions
        all_pending: list[PendingAction] = []
        all_data: list[Any] = []
        messages: list[str] = []
        errors: list[str] = []
        all_actions: list[str] = []

        for result in results:
            if result.message:
                messages.append(result.message)
            if result.data is not None:
                all_data.append(result.data)
            if result.pending_actions:
                all_pending.extend(result.pending_actions)
            if result.error:
                errors.append(f"[{result.agent_name}] {result.error}")
            all_actions.extend(result.actions_taken)

        success = all(r.success for r in results)

        # Build a structured fallback message from raw agent outputs
        if errors and not messages:
            fallback_message = "Some operations encountered errors:\n" + "\n".join(f"  - {e}" for e in errors)
        elif messages:
            fallback_message = "\n\n".join(messages)
            if errors:
                fallback_message += "\n\n**Warnings:**\n" + "\n".join(f"  - {e}" for e in errors)
        else:
            fallback_message = "Operation completed."

        # --- LLM summarization: produce a conversational response ---
        final_message = fallback_message
        if (
            self.llm
            and user_message
            and user_message != "confirmation"
            and user_message != "scan drives"
            and messages
        ):
            final_message = self._summarize_with_llm(
                user_message, fallback_message, all_data,
            )

        return AggregatedResponse(
            message=final_message,
            success=success,
            data=all_data[0] if len(all_data) == 1 else all_data,
            pending_actions=all_pending,
            actions_taken=all_actions,
            errors=errors,
        )

    def _summarize_with_llm(
        self,
        user_question: str,
        raw_message: str,
        data: list[Any],
    ) -> str:
        """Use LLM to rephrase raw agent output into a helpful answer."""
        try:
            # Serialize data for the LLM prompt
            data_json = ""
            if data:
                try:
                    data_json = json.dumps(data, indent=2, default=str)
                    # Truncate if too large for LLM context
                    if len(data_json) > 6000:
                        data_json = data_json[:6000] + "\n... (truncated)"
                except (TypeError, ValueError):
                    data_json = str(data)[:4000]

            prompt = self._summarize_prompt
            prompt = prompt.replace("{user_question}", user_question)
            prompt = prompt.replace("{data_json}", data_json or "(no structured data)")
            prompt = prompt.replace("{raw_message}", raw_message)

            response = self.llm.chat(
                [{"role": "user", "content": prompt}],
                temperature=0.4,
            )
            # Use LLM response if it's non-empty and reasonable
            if response and len(response.strip()) > 20:
                return response.strip()

        except Exception as e:
            logger.warning("LLM summarization failed, using raw output: {}", e)

        return raw_message

    def _load_summarize_prompt(self) -> str:
        prompt_path = (
            Path(__file__).resolve().parents[1]
            / "llm"
            / "prompts"
            / "summarize_results.txt"
        )
        if prompt_path.exists():
            return prompt_path.read_text(encoding="utf-8")
        # Inline fallback
        return (
            "You are a helpful file management assistant. "
            "The user asked: {user_question}\n\n"
            "Here is the raw analysis data:\n{raw_message}\n\n"
            "Structured data:\n{data_json}\n\n"
            "Write a clear, conversational response that directly answers "
            "the user's question using the data above. Use markdown formatting. "
            "Highlight the most important findings first."
        )


class AggregatedResponse:
    """The final combined response to send to the UI."""

    def __init__(
        self,
        message: str,
        success: bool = True,
        data: Any = None,
        pending_actions: list[PendingAction] | None = None,
        actions_taken: list[str] | None = None,
        errors: list[str] | None = None,
    ):
        self.message = message
        self.success = success
        self.data = data
        self.pending_actions = pending_actions or []
        self.actions_taken = actions_taken or []
        self.errors = errors or []

    @property
    def needs_confirmation(self) -> bool:
        return len(self.pending_actions) > 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "message": self.message,
            "success": self.success,
            "data": self.data,
            "needs_confirmation": self.needs_confirmation,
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
            "actions_taken": self.actions_taken,
            "errors": self.errors,
        }
