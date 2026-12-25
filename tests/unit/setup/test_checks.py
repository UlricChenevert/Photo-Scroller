"""The decisions behind setup: when it opens, what it starts with and what it accepts."""
from dataclasses import replace

import pytest

from scripts.config.template_dir import get_template_dir
from scripts.errors import (
    AuthenticationError,
    ConfigError,
    PictureNotFoundError,
    RemoteNotFoundError,
)
from scripts.setup.check_answers import check_answers
from scripts.setup.current_answers import current_answers
from scripts.setup.needs_setup import needs_setup
from scripts.setup.normalize_server_url import normalize_server_url
from scripts.setup.setup_answers import SetupAnswers

CONFIG = '[nextcloud]\nserver_url = "https://cloud.example.com"\nusername = "sam"\n'


def write(folder, config=CONFIG, password=None):
    (folder / "config.toml").write_text(config, encoding="utf-8")
    if password is not None:
        (folder / "secrets.toml").write_text(f'app_password = "{password}"', encoding="utf-8")


@pytest.mark.parametrize(
    "typed, expected",
    [
        ("cloud.example.com", "https://cloud.example.com"),
        ("  https://cloud.example.com/  ", "https://cloud.example.com"),
        ("example.com/nextcloud/", "https://example.com/nextcloud"),
        ("https://example.com/nextcloud/index.php/apps/files/?dir=/x", "https://example.com/nextcloud"),
        ("https://example.com/apps/files/files?dir=/", "https://example.com"),
        ("https://example.com/login?clear=1", "https://example.com"),
        ("https://example.com/remote.php/dav/files/sam/", "https://example.com"),
        ("http://localhost:8080", "http://localhost:8080"),
        ("https://sam:hunter2@example.com", "https://example.com"),
    ],
)
def test_server_address_is_tidied(typed, expected):
    assert normalize_server_url(typed) == expected


@pytest.mark.parametrize("typed", ["", "   ", "https://", "https://[bad", "http://cloud.example.com"])
def test_unusable_server_address(typed):
    with pytest.raises(ConfigError, match="server_url"):
        normalize_server_url(typed)


def test_setup_is_needed_until_everything_is_filled_in(tmp_path):
    assert needs_setup(tmp_path, {})
    write(tmp_path)
    assert needs_setup(tmp_path, {})
    assert not needs_setup(tmp_path, {"NEXTCLOUD_APP_PASSWORD": "x"})
    write(tmp_path, password="x")
    assert not needs_setup(tmp_path, {})


@pytest.mark.parametrize("old", ["https://cloud.example.com", "sam"])
def test_setup_is_needed_for_empty_settings(tmp_path, old):
    write(tmp_path, CONFIG.replace(old, ""), password="x")
    assert needs_setup(tmp_path, {})


def test_setup_is_needed_for_the_untouched_template(tmp_path):
    template = (get_template_dir() / "config.example.toml").read_text(encoding="utf-8")
    write(tmp_path, template, password="x")
    assert needs_setup(tmp_path, {})
    write(tmp_path, template.replace("YOUR-SERVER", "cloud.example.com"), password="x")
    assert needs_setup(tmp_path, {})


def test_broken_config_is_reported_instead_of_hidden(tmp_path):
    write(tmp_path, "not toml")
    with pytest.raises(ConfigError, match="config.toml"):
        needs_setup(tmp_path, {})


@pytest.mark.parametrize("config", [None, "not toml"])
def test_first_setup_starts_with_defaults_not_placeholders(tmp_path, config):
    if config:
        write(tmp_path, config)
    answers, base = current_answers(tmp_path, get_template_dir(), {})
    assert (answers.server_url, answers.username, answers.app_password) == ("", "", "")
    assert (answers.folder, answers.picture_mode) == ("/Photos", "random")
    assert answers.download_directory == "downloads"
    assert base.timeout_seconds == 30


def test_later_setup_starts_with_the_current_settings(tmp_path):
    extra = 'folder = "/Cats"\n[picture]\nmode = "name"\nname = "a.png"\n[download]\ndirectory = "~/pics"'
    write(tmp_path, CONFIG + extra, password="hunter2")
    answers, _ = current_answers(tmp_path, get_template_dir(), {})
    assert answers == SetupAnswers(
        "https://cloud.example.com", "sam", "hunter2", "/Cats", "name", "a.png", "~/pics"
    )
    assert "hunter2" not in repr(answers)


def test_broken_password_file_keeps_the_other_settings(tmp_path):
    write(tmp_path)
    (tmp_path / "secrets.toml").write_text("not toml", encoding="utf-8")
    answers, _ = current_answers(tmp_path, get_template_dir(), {})
    assert (answers.username, answers.app_password) == ("sam", "")


@pytest.fixture
def check(tmp_path, server_config, fake_server):
    answers = SetupAnswers(server_url=fake_server.url, username="sam", app_password="secret")
    return lambda **changes: check_answers(replace(answers, **changes), server_config(), tmp_path)


def test_good_answers(check):
    assert check() == "sam"
    assert check(folder="") == "sam"
    assert check(picture_mode="name", picture_name="a.png") == "sam"


@pytest.mark.parametrize(
    "changes, error, message",
    [
        ({"username": ""}, ConfigError, "Sign in"),
        ({"app_password": ""}, ConfigError, "Sign in"),
        ({"app_password": "wrong"}, AuthenticationError, "app password"),
        ({"folder": "/Nope"}, RemoteNotFoundError, "/Nope"),
        ({"picture_mode": "name"}, ConfigError, "name"),
        ({"picture_mode": "name", "picture_name": "zebra.png"}, PictureNotFoundError, "zebra.png"),
        ({"download_directory": " "}, ConfigError, "download folder"),
    ],
)
def test_bad_answers_are_explained(check, changes, error, message):
    with pytest.raises(error, match=message):
        check(**changes)


def test_email_login_finds_the_user_id(tmp_path, start_fake_server, make_config):
    server = start_fake_server(username="sam@example.com", user_id="sam-42")
    answers = SetupAnswers(server.url, "sam@example.com", "secret")
    assert check_answers(answers, make_config(), tmp_path) == "sam-42"
