import shutil

import tomlkit
from tomlkit.exceptions import TOMLKitError

from scripts.config.replace_file import replace_file
from scripts.errors import ConfigError


def save_config(app_dir, template_dir, settings):
    """Put `settings` ({section: {name: value}}) in config.toml, keeping everything else in it.

    A new file starts from the template. An unreadable one does too, and is kept as a .bak copy.
    """
    path = app_dir / "config.toml"
    document = _read(path) if path.exists() else None
    if document is None or not _sections_are_tables(document, settings):
        if path.exists():
            _keep_copy(path)
        document = _read(template_dir / "config.example.toml")
    for section, values in settings.items():
        if section not in document:
            document[section] = tomlkit.table()
        for name, value in values.items():
            document[section][name] = value
    replace_file(path, tomlkit.dumps(document))


def _read(path):
    try:
        return tomlkit.parse(path.read_text(encoding="utf-8-sig"))
    except (UnicodeDecodeError, TOMLKitError):
        return None
    except OSError as error:
        raise ConfigError(f"Could not read {path}: {error}") from None


def _sections_are_tables(document, settings):
    return all(isinstance(document.get(name, {}), dict) for name in settings)


def _keep_copy(path):
    try:
        shutil.copyfile(path, path.with_name(path.name + ".bak"))
    except OSError as error:
        raise ConfigError(f"Could not save a copy of {path}: {error}") from None
