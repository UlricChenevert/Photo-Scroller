from scripts.config.load_config import PASSWORD_VARIABLE, load_config
from scripts.config.read_toml import read_toml
from scripts.errors import ConfigError
from scripts.pictures.select_picture import MODES
from scripts.setup.setup_answers import SetupAnswers


def current_answers(app_dir, template_dir, env):
    """The answers setup starts with, and the full config they belong to.

    Unreadable settings are replaced by the defaults, because setup is the way to repair them.
    """
    default = SetupAnswers()
    without_password = {PASSWORD_VARIABLE: "not read yet"}
    try:
        config = load_config(app_dir, without_password)
        # Read again as written, because load_config() has turned it into a full path.
        download = read_toml(app_dir / "config.toml").get("download", {})
    except ConfigError:
        config = load_config(template_dir, without_password, "config.example.toml")
        download = {}
    try:
        password = load_config(app_dir, env).app_password
    except ConfigError:
        password = env.get(PASSWORD_VARIABLE, "")

    server_url, username = _text(config.server_url), _text(config.username)
    answers = SetupAnswers(
        server_url="" if server_url == "https://YOUR-SERVER" else server_url,
        username="" if username == "YOUR-USERNAME" else username,
        app_password=_text(password),
        folder=_text(config.folder) or "/",
        picture_mode=config.picture_mode if config.picture_mode in MODES else default.picture_mode,
        picture_name=_text(config.picture_name),
        download_directory=download.get("directory", default.download_directory),
    )
    return answers, config


def _text(value):
    return value if isinstance(value, str) else ""
