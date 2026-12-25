import sys
from pathlib import Path


def get_template_dir():
    """Folder holding the example files: inside the built program, else the project folder."""
    bundle = getattr(sys, "_MEIPASS", None)  # set by PyInstaller
    return Path(bundle) if bundle else Path(__file__).resolve().parents[2]
