import os
import re

MAX_LENGTH = 150
RESERVED = re.compile(r"(con|prn|aux|nul|com\d|lpt\d)(\.|$)", re.IGNORECASE)


def safe_filename(name):
    """Turn a server-supplied name into a plain Windows filename without any path."""
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).rstrip(". ")
    if not name:
        return "picture"
    if RESERVED.match(name):
        name = f"_{name}"
    if len(name) > MAX_LENGTH:
        stem, extension = os.path.splitext(name)
        extension = extension[:20]
        name = stem[: MAX_LENGTH - len(extension)] + extension
    return name
