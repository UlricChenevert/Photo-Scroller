from scripts.config.check_server_url import check_server_url
from scripts.errors import ConfigError
from scripts.pictures.select_picture import MODES


def validate_config(config):
    """Raise ConfigError naming the first setting that is missing or wrong."""
    check_server_url(config.server_url)
    _require(
        _is_text(config.username) and config.username != "YOUR-USERNAME",
        "username must be set to your Nextcloud login name",
    )
    _require(_is_text(config.user_id), "user_id must be text")
    _require(
        _is_text(config.app_password),
        "No app password found. Run Photo Scroller with --setup, or set NEXTCLOUD_APP_PASSWORD",
    )
    _require(
        all(isinstance(f, str) and ".." not in f.split("/") for f in config.folders),
        'folder must be a Nextcloud folder such as "/Photos", or a list of them',
    )
    _require(_is_positive(config.timeout_seconds, (int, float)), "timeout_seconds must be above 0")
    _require(config.picture_mode in MODES, f"mode must be one of: {', '.join(MODES)}")
    _require(
        config.picture_mode != "name" or _is_text(config.picture_name),
        'name must be set when mode is "name"',
    )
    _require(bool(config.extensions), "extensions must list at least one file type")
    _require(isinstance(config.display_enabled, bool), "enabled must be true or false")
    _require(_is_positive(config.max_width, int), "max_width must be a whole number above 0")
    _require(_is_positive(config.max_height, int), "max_height must be a whole number above 0")
    _require(
        _is_positive(config.seconds_per_picture, (int, float))
        and 1 <= config.seconds_per_picture <= 86400,
        "seconds_per_picture must be between 1 and 86400",
    )


def _is_text(value):
    return isinstance(value, str) and bool(value.strip())


def _is_positive(value, types):
    return isinstance(value, types) and not isinstance(value, bool) and value > 0


def _require(condition, message):
    if not condition:
        raise ConfigError(message)
