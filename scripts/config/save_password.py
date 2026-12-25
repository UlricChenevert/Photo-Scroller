import tomlkit

from scripts.config.replace_file import replace_file


def save_password(app_dir, app_password):
    """Store the app password; on Linux only this user can read the file."""
    text = "# Written by Photo Scroller's setup. Never share this file.\n"
    text += tomlkit.dumps({"app_password": app_password})
    replace_file(app_dir / "secrets.toml", text, private=True)
