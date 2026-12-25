"""Drives the real setup window; skipped where there is no desktop."""
import time
import tkinter as tk

import pytest

from scripts.errors import AuthenticationError, NextcloudError
from scripts.setup.setup_answers import SetupAnswers
from scripts.setup.setup_window import SetupWindow

SERVER = "https://cloud.example.com"
SAVED = SetupAnswers(SERVER, "sam", "old-password", "/Photos", "newest", "", "downloads")


@pytest.fixture
def open_window():
    windows = []

    def build(start=SAVED, sign_in=None, check=lambda answers: None):
        try:
            setup = SetupWindow(start, sign_in, check)
        except tk.TclError as error:
            pytest.skip(f"no desktop: {error}")
        windows.append(setup)
        setup.window.update()
        return setup

    yield build
    for setup in windows:
        setup.close()


def wait_for(setup, condition):
    deadline = time.monotonic() + 5
    while not condition():
        assert time.monotonic() < deadline, "timed out"
        if not setup.closed:
            setup.window.update()
        time.sleep(0.01)


def fill(entry, text):
    entry.delete(0, "end")
    entry.insert(0, text)


def message(setup):
    return setup.message.cget("text")


def test_save_keeps_current_settings(open_window):
    setup = open_window()
    assert "Signed in as sam" in setup.status.cget("text")
    setup.save_button.invoke()
    wait_for(setup, lambda: setup.closed)
    assert setup.result == SAVED


def test_browser_sign_in(open_window):
    links = []

    def sign_in(server_url, show_link, cancelled):
        show_link(server_url + "/login")
        links.append(server_url)
        return "kim", "new-password"

    setup = open_window(SetupAnswers(), sign_in)
    fill(setup.server, "cloud.example.com")
    setup.browser_button.invoke()
    wait_for(setup, lambda: "Signed in as kim" in setup.status.cget("text"))
    fill(setup.folder, "/Cats")
    setup.save_button.invoke()
    wait_for(setup, lambda: setup.closed)
    assert links == [SERVER]
    assert setup.result == SetupAnswers(SERVER, "kim", "new-password", "/Cats")


def test_sign_in_can_be_cancelled(open_window):
    setup = open_window(sign_in=lambda url, link, cancelled: cancelled.wait(5) and None)
    setup.browser_button.invoke()
    setup.window.update()
    assert str(setup.save_button.cget("state")) == "disabled"
    assert "Cancel" in setup.browser_button.cget("text")
    setup.browser_button.invoke()
    wait_for(setup, lambda: str(setup.save_button.cget("state")) == "normal")
    assert "Signed in as sam" in setup.status.cget("text")


def test_failed_sign_in_is_shown(open_window):
    def sign_in(*_):
        raise NextcloudError("does not look like Nextcloud")

    setup = open_window(SetupAnswers(server_url=SERVER), sign_in)
    setup.browser_button.invoke()
    wait_for(setup, lambda: "does not look like" in message(setup))
    assert str(setup.save_button.cget("state")) == "normal"


def test_unexpected_failure_does_not_lock_the_window(open_window):
    def sign_in(*_):
        raise RuntimeError("boom")

    setup = open_window(sign_in=sign_in)
    setup.browser_button.invoke()
    wait_for(setup, lambda: "boom" in message(setup))
    assert str(setup.save_button.cget("state")) == "normal"


def test_typed_password(open_window):
    setup = open_window(SetupAnswers(server_url=SERVER))
    assert not setup.manual.winfo_ismapped()
    setup.manual_button.invoke()
    setup.window.update()
    assert setup.manual.winfo_ismapped()
    assert setup.password.cget("show")
    fill(setup.username, "sam")
    fill(setup.password, "typed")
    setup.save_button.invoke()
    wait_for(setup, lambda: setup.closed)
    assert (setup.result.username, setup.result.app_password) == ("sam", "typed")


def test_empty_password_field_keeps_the_saved_one(open_window):
    setup = open_window()
    setup.manual_button.invoke()
    assert (setup.username.get(), setup.password.get()) == ("sam", "")
    setup.save_button.invoke()
    wait_for(setup, lambda: setup.closed)
    assert setup.result.app_password == "old-password"


def test_saved_password_is_not_sent_to_another_server(open_window):
    checked = []
    setup = open_window(check=checked.append)
    fill(setup.server, "other.example.com")
    setup.save_button.invoke()
    wait_for(setup, lambda: setup.closed)
    assert checked[0].app_password == ""


def test_problem_is_shown_and_can_be_corrected(open_window):
    def check(answers):
        if answers.folder == "/Nope":
            raise AuthenticationError("could not find '/Nope'")

    setup = open_window(check=check)
    fill(setup.folder, "/Nope")
    setup.save_button.invoke()
    wait_for(setup, lambda: "/Nope" in message(setup))
    assert not setup.closed
    fill(setup.folder, "/Cats")
    setup.save_button.invoke()
    wait_for(setup, lambda: setup.closed)
    assert setup.result.folder == "/Cats"


def test_bad_server_address_is_shown(open_window):
    setup = open_window()
    fill(setup.server, "http://cloud.example.com")
    setup.save_button.invoke()
    assert "https" in message(setup)
    fill(setup.server, "")
    setup.browser_button.invoke()
    assert "server_url" in message(setup)


def test_picture_name_is_only_asked_when_needed(open_window):
    setup = open_window()
    assert str(setup.picture_name.cget("state")) == "disabled"
    setup.mode.current(3)
    setup.mode.event_generate("<<ComboboxSelected>>")
    setup.window.update()
    fill(setup.picture_name, "a.png")
    setup.save_button.invoke()
    wait_for(setup, lambda: setup.closed)
    assert (setup.result.picture_mode, setup.result.picture_name) == ("name", "a.png")


def test_download_folder_can_be_browsed(open_window, monkeypatch):
    setup = open_window()
    monkeypatch.setattr("tkinter.filedialog.askdirectory", lambda **_: "")
    setup.browse_button.invoke()
    assert setup.download.get() == "downloads"
    monkeypatch.setattr("tkinter.filedialog.askdirectory", lambda **_: "C:/pics")
    setup.browse_button.invoke()
    assert setup.download.get() == "C:/pics"


def test_login_link_can_be_copied(open_window):
    def sign_in(server_url, show_link, cancelled):
        show_link(server_url + "/login")
        cancelled.wait(5)

    setup = open_window(sign_in=sign_in)
    setup.browser_button.invoke()
    wait_for(setup, lambda: setup.link)
    assert str(setup.copy_button.cget("state")) == "normal"
    assert setup.link == SERVER + "/login"


def test_closing_cancels_everything(open_window):
    events = []

    def sign_in(server_url, show_link, cancelled):
        events.append(cancelled)
        cancelled.wait(5)

    setup = open_window(sign_in=sign_in)
    setup.browser_button.invoke()
    wait_for(setup, lambda: events)
    setup.cancel_button.invoke()
    assert setup.closed and setup.result is None
    assert events[0].is_set()
