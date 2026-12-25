from scripts.config.load_config import load_config


def needs_setup(app_dir, env):
    """Whether the server, login or app password still has to be asked for."""
    if not (app_dir / "config.toml").exists():
        return True
    config = load_config(app_dir, env)
    return (
        config.server_url in ("", "https://YOUR-SERVER")
        or config.username in ("", "YOUR-USERNAME")
        or not config.app_password
    )
