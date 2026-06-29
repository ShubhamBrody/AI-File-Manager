"""Agent auto-discovery and registry."""

from __future__ import annotations

from typing import Any

from loguru import logger

from src.agents.base_agent import BaseAgent
from src.constants.agent_types import AgentMode, AgentType


class AgentRegistry:
    """Registry that holds all available agents and looks them up by type/name."""

    def __init__(self) -> None:
        self._agents: dict[str, BaseAgent] = {}

    def register(self, agent: BaseAgent) -> None:
        """Register a single agent instance."""
        self._agents[agent.name] = agent
        logger.debug("Registered agent: {} ({})", agent.name, agent.mode.value)

    def get(self, name: str) -> BaseAgent | None:
        """Get an agent by name."""
        return self._agents.get(name)

    def get_by_type(self, agent_type: AgentType) -> BaseAgent | None:
        """Get an agent by its AgentType enum."""
        for agent in self._agents.values():
            if agent.agent_type == agent_type:
                return agent
        return None

    def get_by_mode(self, mode: AgentMode) -> list[BaseAgent]:
        """Get all agents of a given mode (ask/perform)."""
        return [a for a in self._agents.values() if a.mode == mode]

    def list_all(self) -> list[BaseAgent]:
        """List all registered agents."""
        return list(self._agents.values())

    def inject_services(self, **services: Any) -> None:
        """Inject shared services into all registered agents."""
        for agent in self._agents.values():
            agent.set_services(**services)
        logger.info("Injected services into {} agents", len(self._agents))


def create_default_registry() -> AgentRegistry:
    """Create a registry with all built-in agents."""
    from src.agents.analysis.scanner_agent import ScannerAgent
    from src.agents.analysis.classifier_agent import ClassifierAgent
    from src.agents.analysis.properties_agent import PropertiesAgent
    from src.agents.analysis.statistics_agent import StatisticsAgent
    from src.agents.analysis.idle_detector_agent import IdleDetectorAgent
    from src.agents.analysis.duplicate_detector_agent import DuplicateDetectorAgent
    from src.agents.analysis.space_analyzer_agent import SpaceAnalyzerAgent
    from src.agents.analysis.search_agent import SearchAgent

    from src.agents.action.folder_creator_agent import FolderCreatorAgent
    from src.agents.action.move_agent import MoveAgent
    from src.agents.action.delete_agent import DeleteAgent
    from src.agents.action.rename_agent import RenameAgent
    from src.agents.action.organize_agent import OrganizeAgent
    from src.agents.action.segregation_agent import SegregationAgent
    from src.agents.action.cleanup_agent import CleanupAgent
    from src.agents.action.archive_agent import ArchiveAgent

    registry = AgentRegistry()

    # Analysis agents
    registry.register(ScannerAgent())
    registry.register(ClassifierAgent())
    registry.register(PropertiesAgent())
    registry.register(StatisticsAgent())
    registry.register(IdleDetectorAgent())
    registry.register(DuplicateDetectorAgent())
    registry.register(SpaceAnalyzerAgent())
    registry.register(SearchAgent())

    # Action agents
    registry.register(FolderCreatorAgent())
    registry.register(MoveAgent())
    registry.register(DeleteAgent())
    registry.register(RenameAgent())
    registry.register(OrganizeAgent())
    registry.register(SegregationAgent())
    registry.register(CleanupAgent())
    registry.register(ArchiveAgent())

    logger.info("Agent registry initialized with {} agents", len(registry.list_all()))
    return registry
