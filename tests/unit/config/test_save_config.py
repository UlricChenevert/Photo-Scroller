import os
import tomllib
from pathlib import Path

import pytest

from scripts.config import replace_file as replace_file_module
from scripts.config.app_dir import get_app_dir
from scripts.config.load_config import load_config
from scripts.config.save_config import save_config
from scripts.config.save_password import save_password
from scripts.config.template_dir import get_template_dir
from scripts.errors import ConfigError

NEXTCLOUD = {"server_url": "https://cloud.example.com", "username": "sam", "folder": "/Photos"}


def save(app_dir, **changes):
    save_config(app_dir,get_template_dir(), {"nextcloud": {**NEXTCLOUD, **changes}})


def test_first_save_creates_the_folder_and_starts_from_the_template(tmp_path):
    folder = tmp_path / "new" / "photo-scroller"
    save(folder)
    text = (folder / "config.toml").read_text(encoding="utf-8")
    assert "# add the subpath if there is one" in text
    assert load_config(folder, env={}).server_url == "https://cloud.example.com"
    assert [path.name for path in folder.iterdir()] == ["config.toml"]


def test_comments_and_other_settings_survive(tmp_path):
    path = tmp_path / "config.toml"
    path.write_text(
        '# mine\n[nextcloud]\nusername = "old"  # login\ntimeout_seconds = 20\n[display]\nmax_width = 5\n',
        encoding="utf-8-sig",
    )
    save_config(tmp_path, get_template_dir(), {"nextcloud": NEXTCLOUD, "picture": {"mode": "random"}})
    text = path.read_text(encoding="utf-8")
    assert "# mine" in text and "# login" in text
    data = tomllib.loads(text)
    assert data["nextcloud"] == {**NEXTCLOUD, "timeout_seconds": 20}
    assert (data["picture"], data["display"]) == ({"mode": "random"}, {"max_width": 5})


@pytest.mark.parametrize("value", ['a "quoted" name', "C:\\pics\\new", "été #1", "'x'"])
def test_special_characters(tmp_path, value):
    save(tmp_path, folder=value)
    assert load_config(tmp_path, env={}).folder == value


@pytest.mark.parametrize("broken", ["this is not toml", 'nextcloud = "oops"'])
def test_broken_config_is_replaced_but_kept_as_a_copy(tmp_path, broken):
    (tmp_path / "config.toml").write_text(broken, encoding="utf-8")
    save(tmp_path)
    assert load_config(tmp_path, env={}).username == "sam"
    assert (tmp_path / "config.toml.bak").read_text(encoding="utf-8") == broken


@pytest.mark.parametrize("password", ["plain", 'a"b\\c', "pässword€", "#'''"])
def test_password_round_trip(tmp_path, password):
    save(tmp_path)
    save_password(tmp_path, password)
    assert load_config(tmp_path, env={}).app_password == password


@pytest.mark.skipif(os.name == "nt", reason="Windows has no such permission bits")
def test_only_the_user_can_read_the_password(tmp_path):
    save_password(tmp_path, "x")
    assert (tmp_path / "secrets.toml").stat().st_mode & 0o777 == 0o600


def test_folder_that_cannot_be_created(tmp_path):
    (tmp_path / "file").write_text("x")
    with pytest.raises(ConfigError, match="Could not save"):
        save(tmp_path / "file" / "sub")


def test_failed_save_keeps_the_old_file_and_leaves_nothing_behind(tmp_path, monkeypatch):
    save(tmp_path)
    before = (tmp_path / "config.toml").read_bytes()

    def fail(*_):
        raise OSError("disk full")

    monkeypatch.setattr(replace_file_module.os, "replace", fail)
    with pytest.raises(ConfigError, match="disk full"):
        save(tmp_path, folder="/Other")
    assert (tmp_path / "config.toml").read_bytes() == before
    assert len(list(tmp_path.iterdir())) == 1


def test_templates_come_from_the_bundle_when_built(monkeypatch, tmp_path):
    assert get_template_dir() == get_app_dir()
    monkeypatch.setattr("sys._MEIPASS", str(tmp_path), raising=False)
    assert get_template_dir() == Path(tmp_path)


def test_templates_hold_no_personal_settings():
    text = (get_template_dir() / "config.example.toml").read_text(encoding="utf-8")
    assert "@" not in text
    assert 'server_url = "https://YOUR-SERVER"' in text
