import os
import tempfile

from scripts.errors import ConfigError


def replace_file(path, text, private=False):
    """Write a file in one step, so that a failure never leaves half of it behind."""
    temporary = None
    try:
        path = path.resolve()  # keep a symbolic link and replace what it points to
        path.parent.mkdir(parents=True, exist_ok=True)
        # On Linux mkstemp makes the file readable by the user only.
        handle, temporary = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}-")
        with os.fdopen(handle, "w", encoding="utf-8") as file:
            file.write(text)
        if not private:
            os.chmod(temporary, 0o644)
        os.replace(temporary, path)
    except OSError as error:
        if temporary and os.path.exists(temporary):
            os.unlink(temporary)
        raise ConfigError(f"Could not save {path}: {error}") from None
