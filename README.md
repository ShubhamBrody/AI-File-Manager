# AI File Manager

A multi-agent desktop application for intelligent file management across all your drives. Chat with your files — ask questions about your storage or tell it to organize, clean up, and manage your file system.

## Features

- **Chat Interface** — Natural language interaction for file management
- **Ask Mode** — Query your file system: counts, space usage, duplicates, idle files
- **Perform Mode** — Organize folders, clean junk, move/rename/delete files, create archives
- **16 Specialized Agents** — Each handles a specific task (scanning, classifying, organizing, etc.)
- **Local LLM** — Uses Ollama for intent classification and natural responses (works offline with keyword fallback)
- **Multi-threaded Scanning** — Parallel file indexing across drives using ThreadPoolExecutor
- **SQLite Cache** — Persistent file index with TTL-based freshness
- **Safe Operations** — All destructive actions require confirmation; deletions go to Recycle Bin
- **Dark Theme UI** — Modern PySide6 interface with Catppuccin Mocha colors

## Architecture

```
User Message
    │
    ▼
IntentParser  →  LLM / Keyword classification
    │
    ▼
TaskPlanner   →  Maps intent to agent pipeline (DAG)
    │
    ▼
AgentRouter   →  Executes agents (parallel where safe)
    │
    ▼
ResultAggregator → Combines results into response
    │
    ▼
Chat UI       ←  Display + Confirmation dialogs
```

### Agents

| Agent | Mode | Description |
|-------|------|-------------|
| Scanner | Analysis | Parallel file indexing with os.walk() |
| Classifier | Analysis | Extension-based + LLM fallback classification |
| Properties | Analysis | File/folder metadata |
| Statistics | Analysis | Counts, sizes, category breakdowns |
| Idle Detector | Analysis | Finds files unused for N days |
| Duplicate Detector | Analysis | 3-phase: size → partial hash → full hash |
| Space Analyzer | Analysis | Drive and category space visualization |
| Search | Analysis | Multi-filter file search |
| Folder Creator | Action | Template-based folder structure creation |
| Move | Action | Safe file moving with conflict resolution |
| Delete | Action | Recycle Bin deletion with protection |
| Rename | Action | Single and batch renaming |
| Organize | Action | Auto-organize by type or size |
| Segregation | Action | Folder movability analysis |
| Cleanup | Action | Temp/junk file removal |
| Archive | Action | ZIP/7z creation |

## Requirements

- Python 3.11+
- Windows 10/11
- [Ollama](https://ollama.com/) (optional, for LLM features)

## Setup

```bash
# 1. Clone and navigate to the project
cd "AI File Manager"

# 2. Create virtual environment
python -m venv venv
venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. (Optional) Start Ollama and pull a model
ollama pull mistral

# 5. Run the application
python main.py
```

## Configuration

Edit `config.yaml` to customize:

- **LLM**: Host, model, temperature, timeout
- **Threading**: Max workers, batch size
- **Scanning**: Excluded directories, max depth, idle threshold
- **Safety**: Protected paths, always confirm, Recycle Bin usage
- **UI**: Theme, chat history limit

## Usage Examples

**Ask Mode:**
- "How many movies do I have?"
- "What's taking up space on D: drive?"
- "Find duplicate files"
- "Show me files not used in 6 months"
- "Search for *.pdf files"

**Perform Mode:**
- "Organize my Downloads folder"
- "Clean up temp and junk files"
- "Move all movies to D:\Movies"
- "Delete old setup installers"
- "Archive my project folder"

## Project Structure

```
AI File Manager/
├── main.py                    # Entry point
├── config.yaml                # Configuration
├── requirements.txt           # Dependencies
├── src/
│   ├── constants/             # Enums, file categories, agent types
│   ├── utils/                 # Config, logging, file/drive/hash utilities
│   ├── db/                    # SQLite database, file index, scan cache
│   ├── llm/                   # Ollama client, response parser, prompts
│   ├── core/                  # Thread pool, orchestrator, intent parser
│   ├── agents/                # Base agent, registry
│   │   ├── analysis/          # 8 analysis agents
│   │   └── action/            # 8 action agents
│   └── ui/                    # PySide6 widgets, dark theme
└── data/                      # SQLite DB + logs (auto-created)
```

## License

MIT
