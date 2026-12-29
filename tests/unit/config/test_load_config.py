from pathlib import Path

import pytest

from scripts.config.load_config import load_config
from scripts.errors import ConfigError

MINIMAL = """
[nextcloud]
server_url = "https://cloud.example.com/"
username = "sam"
folder = "/Photos"
"""


def write(tmp_path, config=MINIMAL, secrets=None, encoding="utf-8"):
    (tmp_path / "config.toml").write_text(config, encoding=encoding)
    if secrets is not None:
        (tmp_path / "secrets.toml").write_text(secrets, encoding=encoding)


def test_reads_settings_and_applies_defaults(tmp_path):
    write(tmp_path, secrets='app_password = "from-file"')
    config = load_config(tmp_path, env={})
    assert config.server_url == "https://cloud.example.com"
    assert config.username == "sam"
    assert config.user_id == "sam"
    assert config.folder == "/Photos"
    assert config.app_password == "from-file"
    assert config.picture_mode == "random"
    assert config.seconds_per_picture == 8
    assert ".jpg" in config.extensions
    assert config.download_dir == tmp_path / "downloads"
    assert config.display_enabled is True


def test_explicit_values_override_defaults(tmp_path):
    write(tmp_path, MINIMAL + """
user_id = "id-42"
timeout_seconds = 5
[picture]
mode = "name"
name = "cat.png"
extensions = ["PNG", ".Jpg"]
[download]
directory = "pics"
[display]
enabled = false
max_width = 320
max_height = 200
seconds_per_picture = 2.5
""", secrets='app_password = "x"')
    config = load_config(tmp_path, env={})
    assert config.user_id == "id-42"
    assert config.timeout_seconds == 5
    assert (config.picture_mode, config.picture_name) == ("name", "cat.png")
    assert config.extensions == (".png", ".jpg")
    assert config.download_dir == tmp_path / "pics"
    assert config.display_enabled is False
    assert (config.max_width, config.max_height) == (320, 200)
    assert config.seconds_per_picture == 2.5


def test_download_folder_may_use_home_shortcut(tmp_path):
    write(tmp_path, MINIMAL + "[download]\ndirectory = \"~/Pictures\"")
    assert load_config(tmp_path, env={}).download_dir == Path.home() / "Pictures"


def test_environment_password_wins_over_file(tmp_path):
    write(tmp_path, secrets='app_password = "from-file"')
    config = load_config(tmp_path, env={"NEXTCLOUD_APP_PASSWORD": "from-env"})
    assert config.app_password == "from-env"


def test_password_is_hidden_from_repr(tmp_path):
    write(tmp_path, secrets='app_password = "hunter2"')
    assert "hunter2" not in repr(load_config(tmp_path, env={}))


def test_accepts_notepad_bom(tmp_path):
    write(tmp_path, secrets='app_password = "x"', encoding="utf-8-sig")
    assert load_config(tmp_path, env={}).username == "sam"


def test_missing_config_file(tmp_path):
    with pytest.raises(ConfigError, match="config.toml"):
        load_config(tmp_path, env={})


def test_invalid_toml_names_the_file(tmp_path):
    write(tmp_path, "this is not toml")
    with pytest.raises(ConfigError, match="config.toml"):
        load_config(tmp_path, env={})


def test_broken_secrets_error_does_not_leak_password(tmp_path):
    write(tmp_path, secrets="app_password = hunter2")
    with pytest.raises(ConfigError, match="secrets.toml") as caught:
        load_config(tmp_path, env={})
    assert "hunter2" not in str(caught.value)


@pytest.mark.parametrize(
    "setting, message",
    [
        ("[picture]\nextensions = \".jpg\"", "extensions"),
        ("[picture]\nextensions = [1]", "extensions"),
        ("[download]\ndirectory = 7", "directory"),
    ],
)
def test_setting_of_wrong_type(tmp_path, setting, message):
    write(tmp_path, MINIMAL + setting)
    with pytest.raises(ConfigError, match=message):
        load_config(tmp_path, env={})


def test_config_in_unreadable_encoding(tmp_path):
    write(tmp_path, MINIMAL + "# été", encoding="cp1252")
    with pytest.raises(ConfigError, match="Could not read"):
        load_config(tmp_path, env={})


def test_section_of_wrong_type(tmp_path):
    write(tmp_path, 'nextcloud = "oops"')
    with pytest.raises(ConfigError, match=r"\[nextcloud\]"):
        load_config(tmp_path, env={})


def test_several_folders(tmp_path):
    write(tmp_path, MINIMAL.replace('"/Photos"', '["/Photos", "/Shared"]'))
    config = load_config(tmp_path, env={})
    assert config.folder == "/Photos"
    assert config.folders == ("/Photos", "/Shared")


def test_empty_folder_list_is_rejected_later(tmp_path):
    write(tmp_path, MINIMAL.replace('"/Photos"', "[]"))
    assert load_config(tmp_path, env={}).folder is None
