import io
import os
import threading
import tkinter as tk
import urllib.request

import pytest

from scripts.config.load_config import load_config
from scripts.config.template_dir import get_template_dir
from scripts.errors import ConfigError, DisplayError
from scripts.setup import open_browser as open_browser_module
from scripts.setup import run_setup as module
from scripts.setup import setup_window as window_module
from scripts.setup.open_browser import open_browser
from scripts.setup.sign_in_with_browser import sign_in_with_browser


class Terminal(io.StringIO):
    def isatty(self):
        return True


def run(folder, env=None, **options):
    options = {"use_window": False, "explicit": True, **options}
    return module.run_setup(folder, get_template_dir(), env or {}, **options)


@pytest.fixture
def replies(monkeypatch, fake_server):
    def use(*lines, stream=io.StringIO):
        monkeypatch.setattr("sys.stdin", stream("".join(line + "\n" for line in lines)))

    use(fake_server.url, "p", "sam", "secret", "/Photos", "2", "")
    return use


def test_answers_from_the_terminal_are_saved(tmp_path, replies, fake_server):
    assert run(tmp_path)
    config = load_config(tmp_path, {})
    assert (config.server_url, config.username, config.app_password) == (fake_server.url, "sam", "secret")
    assert (config.user_id, config.picture_mode) == ("sam", "first")
    assert config.download_dir == tmp_path / "downloads"


def test_user_id_is_saved_for_email_logins(tmp_path, replies, start_fake_server):
    server = start_fake_server(username="sam@example.com", user_id="sam-42")
    replies(server.url, "p", "sam@example.com", "secret", "", "", "")
    assert run(tmp_path)
    assert load_config(tmp_path, {}).user_id == "sam-42"


def test_cancel_changes_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(module, "ask_in_terminal", lambda *_: None)
    assert not run(tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_no_terminal_gives_a_clear_message(tmp_path, monkeypatch):
    monkeypatch.setattr("sys.stdin", io.StringIO(""))
    with pytest.raises(ConfigError, match="--setup"):
        run(tmp_path, explicit=False)
    monkeypatch.setattr("sys.stdin", None)
    with pytest.raises(ConfigError, match="--setup"):
        run(tmp_path)


def test_window_is_preferred(tmp_path, monkeypatch, fake_server):
    def ask(start, sign_in, check):
        from dataclasses import replace

        answers = replace(start, server_url=fake_server.url, username="sam", app_password="secret")
        check(answers)
        return answers

    monkeypatch.setattr(module, "ask_in_window", ask)
    assert run(tmp_path, use_window=True)
    assert load_config(tmp_path, {}).username == "sam"


def test_terminal_is_used_without_a_desktop(tmp_path, monkeypatch, replies):
    def fail(*_):
        raise DisplayError("no display")

    monkeypatch.setattr(module, "ask_in_window", fail)
    assert run(tmp_path, use_window=True)


def test_password_from_the_environment_is_not_written(tmp_path, replies, fake_server):
    env = {"NEXTCLOUD_APP_PASSWORD": "secret"}
    assert run(tmp_path, env)
    assert not (tmp_path / "secrets.toml").exists()


def test_warns_when_the_environment_overrides_the_new_password(tmp_path, replies, capsys):
    assert run(tmp_path, {"NEXTCLOUD_APP_PASSWORD": "other"})
    assert "NEXTCLOUD_APP_PASSWORD" in capsys.readouterr().err


def test_ask_in_window_reports_a_missing_desktop(monkeypatch):
    def fail(*_, **__):
        raise tk.TclError("no display")

    monkeypatch.setattr(window_module, "SetupWindow", fail)
    with pytest.raises(DisplayError):
        window_module.ask_in_window(None, None, None)


def test_browser_sign_in_end_to_end(fake_server, server_config, monkeypatch):
    """The 'browser' is a real request to the login page, which counts as granting access."""
    from scripts.setup import sign_in_with_browser as sign_in_module

    monkeypatch.setattr(sign_in_module, "POLL_INTERVAL", 0.01)
    monkeypatch.setattr(
        sign_in_module, "open_browser", lambda url: urllib.request.urlopen(url, timeout=5).close()
    )
    links = []
    result = sign_in_with_browser(server_config(), fake_server.url, links.append, threading.Event())
    assert result == ("sam", "secret")
    assert links[0].startswith(fake_server.url)


def test_browser_does_not_inherit_the_bundled_libraries(monkeypatch):
    """PyInstaller's library path would make the system's browser crash on Linux."""
    seen = []
    monkeypatch.setattr(open_browser_module.sys, "platform", "linux")
    monkeypatch.setattr(open_browser_module.sys, "frozen", True, raising=False)
    monkeypatch.setenv("DISPLAY", ":0")
    monkeypatch.setenv("LD_LIBRARY_PATH", "/tmp/_MEI1")
    monkeypatch.delenv("LD_LIBRARY_PATH_ORIG", raising=False)
    monkeypatch.setattr(
        open_browser_module.webbrowser, "open", lambda url: seen.append(os.environ.get("LD_LIBRARY_PATH"))
    )
    open_browser("https://x")
    monkeypatch.setenv("LD_LIBRARY_PATH_ORIG", "/usr/mine")
    open_browser("https://x")
    assert seen == [None, "/usr/mine"]
    assert os.environ["LD_LIBRARY_PATH"] == "/tmp/_MEI1"


def test_no_text_browser_is_opened_without_a_desktop(monkeypatch):
    monkeypatch.setattr(open_browser_module.sys, "platform", "linux")
    monkeypatch.delenv("DISPLAY", raising=False)
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    monkeypatch.setattr(open_browser_module.webbrowser, "open", lambda url: pytest.fail("opened"))
    open_browser("https://x")


def test_setup_keeps_several_folders_unless_the_folder_changes(tmp_path, replies, fake_server):
    assert run(tmp_path)
    path = tmp_path / "config.toml"
    several = path.read_text(encoding="utf-8").replace('folder = "/Photos"', 'folder = ["/Photos", "/Shared"]')
    path.write_text(several, encoding="utf-8")
    replies("", "", "", "", "")
    assert run(tmp_path)
    assert load_config(tmp_path, {}).folders == ("/Photos", "/Shared")
    replies("", "", "/", "", "")
    assert run(tmp_path)
    assert load_config(tmp_path, {}).folders == ("/",)
