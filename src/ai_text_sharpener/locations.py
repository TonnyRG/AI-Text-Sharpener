"""Shared data directory for Studio projects and optional components."""
import os
from pathlib import Path


def data_root() -> Path:
    if os.name == "nt":
        return Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData/Local")) / "ai-text-sharpener"
    return Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "ai-text-sharpener"
