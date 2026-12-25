import tomllib

from scripts.errors import ConfigError


def read_toml(path):
    """Read a settings file, with readable errors that never repeat its contents."""
    try:
        # utf-8-sig: Notepad may save a byte order mark, which TOML does not allow.
        return tomllib.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        raise ConfigError(f"{path.name} was not found in {path.parent}") from None
    except (OSError, UnicodeDecodeError) as error:
        raise ConfigError(f"Could not read {path}: {error}") from None
    except tomllib.TOMLDecodeError as error:
        # Only the position is safe to repeat: the text may contain the password.
        raise ConfigError(f"{path.name} is not valid TOML: {error}") from None
