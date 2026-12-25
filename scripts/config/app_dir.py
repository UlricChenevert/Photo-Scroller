import os
import sys
from pathlib import Path


def get_app_dir():
    """Folder holding config.toml.

    From source: the project folder. Windows exe: the exe's folder. Linux program: the user's
    config folder, because an installed package cannot write beside itself, unless a config.toml
    was placed beside the program.
    """
    if not getattr(sys, "frozen", False):
        return Path(__file__).resolve().parents[2]
    program_dir = Path(sys.executable).resolve().parent
    if sys.platform == "win32" or (program_dir / "config.toml").exists():
        return program_dir
    configured = Path(os.environ.get("XDG_CONFIG_HOME", ""))
    base = configured if configured.is_absolute() else Path.home() / ".config"
    return base / "photo-scroller"
