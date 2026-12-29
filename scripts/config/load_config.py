from pathlib import Path

from scripts.config.config_model import Config
from scripts.config.read_toml import read_toml
from scripts.errors import ConfigError

PASSWORD_VARIABLE = "NEXTCLOUD_APP_PASSWORD"
DEFAULT_EXTENSIONS = [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".heic", ".heif"]


def load_config(app_dir, env, filename="config.toml"):
    """Read config.toml and the app password. Values are checked by validate_config()."""
    data = read_toml(app_dir / filename)
    nextcloud = _section(data, "nextcloud")
    picture = _section(data, "picture")
    download = _section(data, "download")
    display = _section(data, "display")

    server_url = nextcloud.get("server_url", "")
    username = nextcloud.get("username", "")
    folder = nextcloud.get("folder", "/")
    folders = folder if isinstance(folder, list) else [folder]
    return Config(
        server_url=server_url.strip().rstrip("/") if isinstance(server_url, str) else server_url,
        username=username,
        user_id=nextcloud.get("user_id") or username,
        app_password=_read_password(app_dir, env),
        folder=folders[0] if folders else None,
        more_folders=tuple(folders[1:]),
        timeout_seconds=nextcloud.get("timeout_seconds", 30),
        picture_mode=picture.get("mode", "random"),
        picture_name=picture.get("name", ""),
        extensions=_extensions(picture.get("extensions", DEFAULT_EXTENSIONS)),
        download_dir=app_dir / _directory(download.get("directory", "downloads")),
        display_enabled=display.get("enabled", True),
        max_width=display.get("max_width", 1200),
        max_height=display.get("max_height", 800),
        seconds_per_picture=display.get("seconds_per_picture", 8),
    )


def _read_password(app_dir, env):
    if env.get(PASSWORD_VARIABLE):
        return env[PASSWORD_VARIABLE]
    path = app_dir / "secrets.toml"
    return read_toml(path).get("app_password", "") if path.exists() else ""


def _section(data, name):
    section = data.get(name, {})
    if not isinstance(section, dict):
        raise ConfigError(f"[{name}] in config.toml must be a section")
    return section


def _extensions(values):
    if not isinstance(values, list) or not all(isinstance(v, str) and v for v in values):
        raise ConfigError('extensions in config.toml must be a list such as [".jpg", ".png"]')
    return tuple("." + value.lower().lstrip(".") for value in values)


def _directory(value):
    if not isinstance(value, str) or not value:
        raise ConfigError("directory in config.toml must be a folder name or path")
    return Path(value).expanduser()
