"""Orchestrator — The central brain that wires intent parsing, planning, routing, and response aggregation."""

from __future__ import annotations

from typing import Any

from loguru import logger

from src.agents.agent_registry import AgentRegistry
from src.agents.base_agent import AgentTask
from src.core.agent_router import AgentRouter
from src.core.confirmation_manager import ConfirmationManager
from src.core.intent_parser import IntentParser
from src.core.result_aggregator import AggregatedResponse, ResultAggregator
from src.core.task_planner import TaskPlan, TaskPlanner
from src.core.thread_pool import ThreadPoolManager
from src.db.conversation_store import ConversationStore
from src.db.database import Database
from src.db.file_index import FileIndex
from src.db.scan_cache import ScanCache
from src.llm.ollama_client import OllamaClient


# Canned responses for meta intents
_GREETING_RESPONSE = (
    "Hello! I'm your **AI File Manager**. I can help you:\n\n"
    "**Ask me about your files:**\n"
    "  - How many movies do I have?\n"
    "  - What's taking up space on D: drive?\n"
    "  - Find duplicate files\n"
    "  - Show me idle/unused files\n\n"
    "**Tell me to do things:**\n"
    "  - Organize my Downloads folder\n"
    "  - Delete old setup files\n"
    "  - Clean up temp/junk files\n"
    "  - Move all movies to D:\\Movies\n\n"
    "Type **help** to see all available commands."
)

_HELP_RESPONSE = (
    "**Available Commands:**\n\n"
    "📊 **Ask Mode (Queries):**\n"
    "  - *How many [movies/games/music/etc.] do I have?*\n"
    "  - *How much space do [movies/games] take?*\n"
    "  - *Show me my drives*\n"
    "  - *Find large files*\n"
    "  - *Find duplicate files*\n"
    "  - *Show idle/unused files*\n"
    "  - *Space breakdown by category*\n"
    "  - *Properties of [path]*\n"
    "  - *Search for [filename]*\n\n"
    "⚡ **Perform Mode (Actions):**\n"
    "  - *Organize my [folder]*\n"
    "  - *Delete [category] files*\n"
    "  - *Move [files] to [destination]*\n"
    "  - *Clean up temp/junk files*\n"
    "  - *Create folders for [purpose]*\n"
    "  - *Archive/compress [files]*\n"
    "  - *Rename [files]*\n\n"
    "All destructive operations will ask for your confirmation first."
)

_UNCLEAR_RESPONSE = (
    "I'm not sure what you'd like me to do. Could you rephrase your request?\n\n"
    "Try something like:\n"
    "  - *How many movies do I have?*\n"
    "  - *Organize my Downloads folder*\n"
    "  - *Show me my drives*\n\n"
    "Type **help** to see all available commands."
)


class Orchestrator:
    """Main orchestrator — processes user messages end-to-end.

    Flow: message → IntentParser → TaskPlanner → AgentRouter → ResultAggregator
    """

    def __init__(
        self,
        db: Database,
        llm: OllamaClient | None,
        registry: AgentRegistry,
        thread_pool: ThreadPoolManager,
    ):
        self.db = db
        self.llm = llm
        self.registry = registry
        self.thread_pool = thread_pool

        # Sub-components
        self.file_index = FileIndex(db)
        self.scan_cache = ScanCache(db)
        self.conversation_store = ConversationStore(db)
        self.intent_parser = IntentParser(llm)
        self.task_planner = TaskPlanner()
        self.agent_router = AgentRouter(registry, thread_pool)
        self.result_aggregator = ResultAggregator(llm)
        self.confirmation_manager = ConfirmationManager()

        # Current conversation
        self._conversation_id: int | None = None

        # Inject services into all agents
        registry.inject_services(
            llm=llm,
            db=db,
            file_index=self.file_index,
            scan_cache=self.scan_cache,
            thread_pool=thread_pool,
        )

        logger.info("Orchestrator initialized")

    @property
    def conversation_id(self) -> int:
        if self._conversation_id is None:
            self._conversation_id = self.conversation_store.create_conversation()
        return self._conversation_id

    def process_message(
        self, message: str, progress_callback: Any = None,
    ) -> AggregatedResponse:
        """Process a user message and return a response.

        Args:
            message: The user's chat message.
            progress_callback: Optional callable(step: str, detail: str) for UI progress.
        """
        def _progress(step: str, detail: str = "") -> None:
            if progress_callback:
                progress_callback(step, detail)

        logger.info("Processing message: {}", message[:100])
        _progress("Understanding your request", "Parsing intent...")

        # Save user message
        self.conversation_store.add_message(self.conversation_id, "user", message)

        # Step 1: Parse intent
        parsed = self.intent_parser.parse(message)
        intent = parsed.get("intent", "unclear")
        confidence = parsed.get("confidence", 0)
        logger.info("Parsed intent: {} (confidence: {})", intent, confidence)
        _progress("Identified intent", f"{intent.replace('_', ' ').title()} (confidence: {confidence:.0%})")

        # Step 2: Handle meta intents
        if intent == "greeting":
            return self._respond(_GREETING_RESPONSE)
        if intent == "help":
            return self._respond(_HELP_RESPONSE)
        if intent == "unclear" or confidence < 0.3:
            return self._respond(_UNCLEAR_RESPONSE, success=False)

        # Step 3: Create task plan
        _progress("Planning execution", "Building agent pipeline...")
        plan = self.task_planner.plan(parsed)
        if not plan:
            return self._respond(_UNCLEAR_RESPONSE, success=False)

        logger.info("Task plan: {} steps (mode={})", len(plan.steps), plan.mode)
        _progress(
            "Execution plan ready",
            f"{len(plan.steps)} agent(s) • {plan.mode.upper()} mode",
        )

        # Step 4: Check if data is stale and we need a scan first
        # Space-related queries can still show drive stats without a scan
        if plan.mode == "ask" and intent not in {
            "list_drives", "general_question", "disk_usage", "space_breakdown",
        }:
            needs_scan = not self._has_fresh_data()
            if needs_scan:
                return self._respond(
                    "I need to scan your drives first to answer that question. "
                    "Please wait while I index your files...\n\n"
                    "*Use 'scan' or 'scan all drives' to start indexing.*"
                )

        # Step 5: Execute the plan
        for step in plan.steps:
            agent = self.registry.get_by_type(step.agent_type)
            agent_label = agent.name if agent else step.agent_type.value
            _progress(f"Running {agent_label}", agent.description if agent else "")
        results = self.agent_router.execute(plan)

        # Step 6: Aggregate results
        _progress("Preparing response", "Combining results...")
        response = self.result_aggregator.aggregate(results, message)

        # Step 7: Handle pending confirmations
        if response.needs_confirmation:
            request = self.confirmation_manager.queue(
                response.pending_actions,
                description=message,
            )
            response.message += f"\n\n**Do you want to proceed?** (Confirmation ID: {request.request_id})"

        # Save assistant response
        self.conversation_store.add_message(
            self.conversation_id, "assistant", response.message
        )

        return response

    def confirm_action(self, request_id: str) -> AggregatedResponse:
        """Execute a previously queued confirmation request."""
        actions = self.confirmation_manager.confirm(request_id)
        if not actions:
            return self._respond("No pending confirmation found with that ID.", success=False)

        # Re-execute the relevant agent with confirmed=True
        # Group actions by type and find the appropriate agent
        action_types = {a.action_type for a in actions}
        results = []

        for action_type in action_types:
            type_actions = [a for a in actions if a.action_type == action_type]
            agent_name = self._action_type_to_agent(action_type)
            agent = self.registry.get(agent_name)

            if agent:
                task = AgentTask(
                    intent=action_type,
                    target_paths=[a.target_path for a in type_actions],
                    options={"confirmed": True},
                )
                try:
                    result = agent.execute(task)
                    results.append(result)
                except Exception as e:
                    from src.agents.base_agent import AgentResult
                    results.append(AgentResult(
                        success=False, agent_name=agent_name, error=str(e)
                    ))

        response = self.result_aggregator.aggregate(results, "confirmation")
        self.conversation_store.add_message(
            self.conversation_id, "assistant", response.message
        )
        return response

    def reject_action(self, request_id: str) -> AggregatedResponse:
        """Reject a pending confirmation."""
        if self.confirmation_manager.reject(request_id):
            return self._respond("Operation cancelled.")
        return self._respond("No pending confirmation found.", success=False)

    def scan_drives(
        self, paths: list[str] | None = None, progress_callback: Any = None,
    ) -> AggregatedResponse:
        """Trigger a drive scan."""
        def _progress(step: str, detail: str = "") -> None:
            if progress_callback:
                progress_callback(step, detail)

        scanner = self.registry.get("scanner")
        if not scanner:
            return self._respond("Scanner agent not available.", success=False)

        _progress("Discovering drives", "Enumerating partitions...")
        task = AgentTask(
            intent="scan",
            target_paths=paths or [],
        )
        _progress("Scanning file system", "Indexing files across drives...")
        result = scanner.execute(task)
        _progress("Finalizing", "Building index...")
        response = self.result_aggregator.aggregate([result], "scan drives")
        return response

    def _has_fresh_data(self) -> bool:
        """Check if we have any recent scan data."""
        stats = self.file_index.get_total_stats()
        return stats.get("file_count", 0) > 0

    def _respond(self, message: str, success: bool = True) -> AggregatedResponse:
        """Quick response helper."""
        self.conversation_store.add_message(
            self.conversation_id, "assistant", message
        )
        return AggregatedResponse(message=message, success=success)

    def _action_type_to_agent(self, action_type: str) -> str:
        """Map action types to agent names."""
        mapping = {
            "delete": "delete",
            "move": "move",
            "rename": "rename",
            "create_folder": "folder_creator",
            "organize_move": "organize",
            "cleanup_delete": "cleanup",
            "archive": "archive",
        }
        return mapping.get(action_type, action_type)
