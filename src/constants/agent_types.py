"""Agent type enums and intent definitions."""

from enum import Enum


class AgentMode(str, Enum):
    ASK = "ask"
    PERFORM = "perform"


class AgentType(str, Enum):
    # Analysis agents (Ask Mode)
    SCANNER = "scanner"
    CLASSIFIER = "classifier"
    PROPERTIES = "properties"
    STATISTICS = "statistics"
    IDLE_DETECTOR = "idle_detector"
    DUPLICATE_DETECTOR = "duplicate_detector"
    SPACE_ANALYZER = "space_analyzer"
    SEARCH = "search"

    # Action agents (Perform Mode)
    FOLDER_CREATOR = "folder_creator"
    MOVE = "move"
    DELETE = "delete"
    RENAME = "rename"
    ORGANIZE = "organize"
    SEGREGATION = "segregation"
    CLEANUP = "cleanup"
    ARCHIVE = "archive"


class UserIntent(str, Enum):
    # --- Ask intents ---
    COUNT_FILES = "count_files"
    DISK_USAGE = "disk_usage"
    FILE_INFO = "file_info"
    FIND_FILES = "find_files"
    FIND_DUPLICATES = "find_duplicates"
    FIND_IDLE = "find_idle"
    SPACE_BREAKDOWN = "space_breakdown"
    LIST_DRIVES = "list_drives"
    GENERAL_QUESTION = "general_question"

    # --- Perform intents ---
    ORGANIZE_FILES = "organize_files"
    DELETE_FILES = "delete_files"
    MOVE_FILES = "move_files"
    RENAME_FILES = "rename_files"
    CREATE_FOLDERS = "create_folders"
    CLEANUP_JUNK = "cleanup_junk"
    ARCHIVE_FILES = "archive_files"

    # --- Meta ---
    UNCLEAR = "unclear"
    GREETING = "greeting"
    HELP = "help"


# Maps intents to the agent pipeline needed to fulfill them
INTENT_AGENT_MAP: dict[UserIntent, list[AgentType]] = {
    # Single-agent intents
    UserIntent.COUNT_FILES:     [AgentType.STATISTICS],
    UserIntent.DISK_USAGE:      [AgentType.SPACE_ANALYZER],
    UserIntent.FILE_INFO:       [AgentType.PROPERTIES],
    UserIntent.FIND_FILES:      [AgentType.SEARCH],
    UserIntent.FIND_DUPLICATES: [AgentType.DUPLICATE_DETECTOR],
    UserIntent.FIND_IDLE:       [AgentType.IDLE_DETECTOR],
    UserIntent.SPACE_BREAKDOWN: [AgentType.SPACE_ANALYZER],
    UserIntent.LIST_DRIVES:     [AgentType.SPACE_ANALYZER],

    # Multi-agent pipelines
    UserIntent.ORGANIZE_FILES:  [AgentType.SCANNER, AgentType.CLASSIFIER,
                                 AgentType.SEGREGATION, AgentType.ORGANIZE],
    UserIntent.DELETE_FILES:     [AgentType.SEARCH, AgentType.DELETE],
    UserIntent.MOVE_FILES:      [AgentType.SEGREGATION, AgentType.MOVE],
    UserIntent.RENAME_FILES:    [AgentType.RENAME],
    UserIntent.CREATE_FOLDERS:  [AgentType.FOLDER_CREATOR],
    UserIntent.CLEANUP_JUNK:    [AgentType.CLEANUP],
    UserIntent.ARCHIVE_FILES:   [AgentType.ARCHIVE],
}
