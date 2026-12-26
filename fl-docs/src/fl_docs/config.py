"""Paths and defaults. Everything can be overridden with environment variables."""

import os
import re
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.environ.get("FL_DOCS_DATA_DIR", PROJECT_DIR / "data"))
DB_PATH = DATA_DIR / "fl-docs.db"
MODEL_CACHE_DIR = DATA_DIR / "models"
DEFAULT_MODEL = os.environ.get("FL_DOCS_MODEL", "BAAI/bge-base-en-v1.5")

ONLINE_MANUAL = "https://www.image-line.com/fl-studio-learning/fl-studio-online-manual/html/"
INSTALL_ROOTS = (
    Path("/mnt/c/Program Files/Image-Line"),
    Path("C:/Program Files/Image-Line"),
)


def find_help_dir() -> Path:
    """The Help folder to read: FL_STUDIO_HELP_DIR, or the newest installed version."""
    override = os.environ.get("FL_STUDIO_HELP_DIR")
    if override:
        return Path(override)
    found = [
        (int(match.group(1)), folder / "Help")
        for root in INSTALL_ROOTS
        if root.is_dir()
        for folder in root.iterdir()
        if (match := re.fullmatch(r"FL Studio (\d+)", folder.name))
        and (folder / "Help" / "html").is_dir()
    ]
    if not found:
        raise FileNotFoundError(
            "No FL Studio offline help found. Install it, or set FL_STUDIO_HELP_DIR."
        )
    return max(found)[1]
