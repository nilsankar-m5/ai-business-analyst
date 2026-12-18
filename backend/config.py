import json
from pathlib import Path

# Project root directory
BASE_DIR = Path(__file__).resolve().parent.parent
APP_VERSION = (BASE_DIR / "VERSION").read_text(encoding="utf-8").strip()
APP_IDENTITY = json.loads((BASE_DIR / "APPLICATION.json").read_text(encoding="utf-8"))

# Runtime storage directories
STORAGE_DIR = BASE_DIR / "storage"
DATABASE_DIR = STORAGE_DIR / "database"
ORIGINAL_DATA_DIR = STORAGE_DIR / "datasets" / "original"
PROCESSED_DATA_DIR = STORAGE_DIR / "datasets" / "processed"
REPORTS_DIR = STORAGE_DIR / "reports"
CACHE_DIR = STORAGE_DIR / "cache"
LOGS_DIR = STORAGE_DIR / "logs"

# SQLite database
DATABASE_PATH = DATABASE_DIR / "business_analyst.db"


def initialize_storage():
    directories = [
        DATABASE_DIR,
        ORIGINAL_DATA_DIR,
        PROCESSED_DATA_DIR,
        REPORTS_DIR,
        CACHE_DIR,
        LOGS_DIR,
    ]

    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)
