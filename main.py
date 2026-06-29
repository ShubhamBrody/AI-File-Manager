"""AI File Manager — Main entry point."""

from __future__ import annotations

import sys
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def main() -> None:
    from loguru import logger

    from src.utils.config import load_config
    from src.utils.logger import setup_logging

    # Load config
    config = load_config()
    setup_logging()
    logger.info("Starting AI File Manager...")

    # Initialize database
    from src.db.database import Database

    db = Database()
    logger.info("Database ready")

    # Initialize LLM client
    from src.llm.ollama_client import OllamaClient

    llm_config = config.get("llm", {})
    llm = OllamaClient(
        host=llm_config.get("host", "http://localhost:11434"),
        model=llm_config.get("model", "mistral"),
        timeout=llm_config.get("timeout", 30),
    )

    if llm.is_available():
        logger.info("Ollama connected (model: {})", llm_config.get("model", "mistral"))
    else:
        logger.warning("Ollama not available — running in keyword-only mode")

    # Initialize thread pool
    from src.core.thread_pool import ThreadPoolManager

    thread_config = config.get("threading", {})
    thread_pool = ThreadPoolManager(
        max_workers=thread_config.get("max_workers", 8),
    )

    # Create agent registry
    from src.agents.agent_registry import create_default_registry

    registry = create_default_registry()
    logger.info("Agent registry created ({} agents)", len(registry.list_all()))

    # Create orchestrator
    from src.core.orchestrator import Orchestrator

    orchestrator = Orchestrator(
        db=db,
        llm=llm if llm.is_available() else None,
        registry=registry,
        thread_pool=thread_pool,
    )

    # Launch PySide6 application
    from PySide6.QtWidgets import QApplication

    from src.ui.main_window import MainWindow

    app = QApplication(sys.argv)
    app.setApplicationName("AI File Manager")
    app.setApplicationVersion("1.0.0")

    window = MainWindow(orchestrator)
    window.show()

    logger.info("Application running")
    exit_code = app.exec()

    # Cleanup
    logger.info("Shutting down...")
    thread_pool.shutdown()
    db.close()
    logger.info("Goodbye!")

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
