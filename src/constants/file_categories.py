"""File extension → category mapping and agent type definitions."""

from enum import Enum


class FileCategory(str, Enum):
    MOVIES = "movies"
    MUSIC = "music"
    IMAGES = "images"
    DOCUMENTS = "documents"
    CODE = "code"
    ARCHIVES = "archives"
    GAMES = "games"
    SOFTWARE = "software"
    EBOOKS = "ebooks"
    TORRENTS = "torrents"
    DATABASES = "databases"
    FONTS = "fonts"
    DISK_IMAGES = "disk_images"
    TEMP = "temp"
    SYSTEM = "system"
    UNKNOWN = "unknown"


# Extension → FileCategory mapping (lowercase, with dot)
EXTENSION_CATEGORY_MAP: dict[str, FileCategory] = {
    # --- Movies / Video ---
    ".mp4": FileCategory.MOVIES,
    ".mkv": FileCategory.MOVIES,
    ".avi": FileCategory.MOVIES,
    ".mov": FileCategory.MOVIES,
    ".wmv": FileCategory.MOVIES,
    ".flv": FileCategory.MOVIES,
    ".webm": FileCategory.MOVIES,
    ".m4v": FileCategory.MOVIES,
    ".mpg": FileCategory.MOVIES,
    ".mpeg": FileCategory.MOVIES,
    ".3gp": FileCategory.MOVIES,
    ".vob": FileCategory.MOVIES,
    ".ts": FileCategory.MOVIES,
    ".rmvb": FileCategory.MOVIES,
    ".srt": FileCategory.MOVIES,  # subtitles travel with movies
    ".sub": FileCategory.MOVIES,
    ".ass": FileCategory.MOVIES,
    # --- Music / Audio ---
    ".mp3": FileCategory.MUSIC,
    ".flac": FileCategory.MUSIC,
    ".wav": FileCategory.MUSIC,
    ".aac": FileCategory.MUSIC,
    ".ogg": FileCategory.MUSIC,
    ".wma": FileCategory.MUSIC,
    ".m4a": FileCategory.MUSIC,
    ".opus": FileCategory.MUSIC,
    ".aiff": FileCategory.MUSIC,
    ".alac": FileCategory.MUSIC,
    ".mid": FileCategory.MUSIC,
    ".midi": FileCategory.MUSIC,
    # --- Images ---
    ".jpg": FileCategory.IMAGES,
    ".jpeg": FileCategory.IMAGES,
    ".png": FileCategory.IMAGES,
    ".gif": FileCategory.IMAGES,
    ".bmp": FileCategory.IMAGES,
    ".svg": FileCategory.IMAGES,
    ".webp": FileCategory.IMAGES,
    ".tiff": FileCategory.IMAGES,
    ".tif": FileCategory.IMAGES,
    ".ico": FileCategory.IMAGES,
    ".heic": FileCategory.IMAGES,
    ".heif": FileCategory.IMAGES,
    ".raw": FileCategory.IMAGES,
    ".cr2": FileCategory.IMAGES,
    ".nef": FileCategory.IMAGES,
    ".psd": FileCategory.IMAGES,
    ".ai": FileCategory.IMAGES,
    # --- Documents ---
    ".pdf": FileCategory.DOCUMENTS,
    ".doc": FileCategory.DOCUMENTS,
    ".docx": FileCategory.DOCUMENTS,
    ".xls": FileCategory.DOCUMENTS,
    ".xlsx": FileCategory.DOCUMENTS,
    ".ppt": FileCategory.DOCUMENTS,
    ".pptx": FileCategory.DOCUMENTS,
    ".txt": FileCategory.DOCUMENTS,
    ".rtf": FileCategory.DOCUMENTS,
    ".odt": FileCategory.DOCUMENTS,
    ".ods": FileCategory.DOCUMENTS,
    ".odp": FileCategory.DOCUMENTS,
    ".csv": FileCategory.DOCUMENTS,
    ".md": FileCategory.DOCUMENTS,
    ".tex": FileCategory.DOCUMENTS,
    ".log": FileCategory.DOCUMENTS,
    # --- Code ---
    ".py": FileCategory.CODE,
    ".js": FileCategory.CODE,
    ".jsx": FileCategory.CODE,
    ".ts": FileCategory.CODE,  # Note: .ts is overridden — video takes priority in map
    ".tsx": FileCategory.CODE,
    ".java": FileCategory.CODE,
    ".cpp": FileCategory.CODE,
    ".c": FileCategory.CODE,
    ".h": FileCategory.CODE,
    ".hpp": FileCategory.CODE,
    ".cs": FileCategory.CODE,
    ".go": FileCategory.CODE,
    ".rs": FileCategory.CODE,
    ".rb": FileCategory.CODE,
    ".php": FileCategory.CODE,
    ".swift": FileCategory.CODE,
    ".kt": FileCategory.CODE,
    ".scala": FileCategory.CODE,
    ".html": FileCategory.CODE,
    ".css": FileCategory.CODE,
    ".scss": FileCategory.CODE,
    ".less": FileCategory.CODE,
    ".json": FileCategory.CODE,
    ".xml": FileCategory.CODE,
    ".yaml": FileCategory.CODE,
    ".yml": FileCategory.CODE,
    ".toml": FileCategory.CODE,
    ".ini": FileCategory.CODE,
    ".cfg": FileCategory.CODE,
    ".sh": FileCategory.CODE,
    ".bat": FileCategory.CODE,
    ".ps1": FileCategory.CODE,
    ".sql": FileCategory.CODE,
    ".r": FileCategory.CODE,
    ".m": FileCategory.CODE,
    ".ipynb": FileCategory.CODE,
    # --- Archives ---
    ".zip": FileCategory.ARCHIVES,
    ".rar": FileCategory.ARCHIVES,
    ".7z": FileCategory.ARCHIVES,
    ".tar": FileCategory.ARCHIVES,
    ".gz": FileCategory.ARCHIVES,
    ".bz2": FileCategory.ARCHIVES,
    ".xz": FileCategory.ARCHIVES,
    ".tgz": FileCategory.ARCHIVES,
    ".cab": FileCategory.ARCHIVES,
    ".lzma": FileCategory.ARCHIVES,
    # --- Disk Images ---
    ".iso": FileCategory.DISK_IMAGES,
    ".img": FileCategory.DISK_IMAGES,
    ".bin": FileCategory.DISK_IMAGES,
    ".cue": FileCategory.DISK_IMAGES,
    ".nrg": FileCategory.DISK_IMAGES,
    ".vhd": FileCategory.DISK_IMAGES,
    ".vhdx": FileCategory.DISK_IMAGES,
    ".vmdk": FileCategory.DISK_IMAGES,
    # --- Installers / Software ---
    ".msi": FileCategory.SOFTWARE,
    ".exe": FileCategory.SOFTWARE,  # Default; classifier refines (game vs software)
    ".dmg": FileCategory.SOFTWARE,
    ".deb": FileCategory.SOFTWARE,
    ".rpm": FileCategory.SOFTWARE,
    ".appx": FileCategory.SOFTWARE,
    ".msix": FileCategory.SOFTWARE,
    # --- eBooks ---
    ".epub": FileCategory.EBOOKS,
    ".mobi": FileCategory.EBOOKS,
    ".azw": FileCategory.EBOOKS,
    ".azw3": FileCategory.EBOOKS,
    ".djvu": FileCategory.EBOOKS,
    ".fb2": FileCategory.EBOOKS,
    # --- Torrents ---
    ".torrent": FileCategory.TORRENTS,
    # --- Databases ---
    ".db": FileCategory.DATABASES,
    ".sqlite": FileCategory.DATABASES,
    ".sqlite3": FileCategory.DATABASES,
    ".mdb": FileCategory.DATABASES,
    ".accdb": FileCategory.DATABASES,
    # --- Fonts ---
    ".ttf": FileCategory.FONTS,
    ".otf": FileCategory.FONTS,
    ".woff": FileCategory.FONTS,
    ".woff2": FileCategory.FONTS,
    # --- Temp / Junk ---
    ".tmp": FileCategory.TEMP,
    ".bak": FileCategory.TEMP,
    ".cache": FileCategory.TEMP,
    ".swp": FileCategory.TEMP,
    ".old": FileCategory.TEMP,
    ".crdownload": FileCategory.TEMP,
    ".part": FileCategory.TEMP,
    # --- System ---
    ".dll": FileCategory.SYSTEM,
    ".sys": FileCategory.SYSTEM,
    ".drv": FileCategory.SYSTEM,
    ".dat": FileCategory.SYSTEM,
    ".inf": FileCategory.SYSTEM,
    ".lnk": FileCategory.SYSTEM,
}

# Well-known junk filenames (case-insensitive)
JUNK_FILENAMES: set[str] = {
    "thumbs.db",
    "desktop.ini",
    ".ds_store",
    ".thumbs",
    "ntuser.dat",
    "ntuser.dat.log",
    "ntuser.ini",
    "pagefile.sys",
    "hiberfil.sys",
    "swapfile.sys",
}

# Well-known temp/cache directories (case-insensitive)
JUNK_DIRECTORIES: set[str] = {
    "__pycache__",
    ".cache",
    ".tmp",
    "temp",
    "tmp",
    "cache",
    ".vscode",
    ".vs",
    "node_modules",
    "build",
    "dist",
    "out",
    ".gradle",
    ".mvn",
    "target",
    "bin",
    "obj",
    "debug",
    "release",
}

# Category display names and colors (for UI)
CATEGORY_DISPLAY: dict[FileCategory, dict] = {
    FileCategory.MOVIES:      {"label": "Movies & Videos", "color": "#9b59b6"},
    FileCategory.MUSIC:       {"label": "Music & Audio",   "color": "#e74c3c"},
    FileCategory.IMAGES:      {"label": "Images",          "color": "#e67e22"},
    FileCategory.DOCUMENTS:   {"label": "Documents",       "color": "#3498db"},
    FileCategory.CODE:        {"label": "Code & Scripts",  "color": "#2ecc71"},
    FileCategory.ARCHIVES:    {"label": "Archives",        "color": "#f39c12"},
    FileCategory.GAMES:       {"label": "Games",           "color": "#1abc9c"},
    FileCategory.SOFTWARE:    {"label": "Software",        "color": "#34495e"},
    FileCategory.EBOOKS:      {"label": "eBooks",          "color": "#8e44ad"},
    FileCategory.TORRENTS:    {"label": "Torrents",        "color": "#7f8c8d"},
    FileCategory.DATABASES:   {"label": "Databases",       "color": "#d35400"},
    FileCategory.FONTS:       {"label": "Fonts",           "color": "#c0392b"},
    FileCategory.DISK_IMAGES: {"label": "Disk Images",     "color": "#16a085"},
    FileCategory.TEMP:        {"label": "Temp / Junk",     "color": "#95a5a6"},
    FileCategory.SYSTEM:      {"label": "System Files",    "color": "#2c3e50"},
    FileCategory.UNKNOWN:     {"label": "Unknown",         "color": "#bdc3c7"},
}
