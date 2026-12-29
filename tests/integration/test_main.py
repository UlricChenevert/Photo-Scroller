"""The whole program against the fake server, driven the way a user runs it."""
import io

import pytest

import main as app
from scripts.config.load_config import load_config
from scripts.version import VERSION


@pytest.fixture
def project(tmp_path, fake_server):
    """An app folder with config.toml and secrets.toml for the fake server."""

    def build(folder="/Photos", mode="first", name="", password="secret", url=fake_server.url):
        (tmp_path / "config.toml").write_text(
            f"""
[nextcloud]
server_url = "{url}"
username = "sam"
folder = "{folder}"
timeout_seconds = 5
[picture]
mode = "{mode}"
name = "{name}"
""",
            encoding="utf-8",
        )
        (tmp_path / "secrets.toml").write_text(f'app_password = "{password}"', encoding="utf-8")
        return tmp_path

    return build


@pytest.fixture
def shown(monkeypatch):
    calls = []
    monkeypatch.setattr(app, "show_picture", lambda *arguments: calls.append(arguments))
    return calls


def run(folder, *arguments):
    return app.main(list(arguments), app_dir=folder, env={})


@pytest.mark.parametrize(
    "mode, name, expected",
    [
        ("first", "", "a.png"),
        ("newest", "", "b #1 été.png"),
        ("name", "b #1 été.png", "b #1 été.png"),
    ],
)
def test_downloads_and_shows_the_configured_picture(
    project, shown, fake_server, capsys, mode, name, expected
):
    folder = project(mode=mode, name=name)
    assert run(folder) == 0
    saved = folder / "downloads" / expected
    assert saved.read_bytes() == fake_server.files[f"Photos/{expected}"][0]
    assert str(saved) in capsys.readouterr().out
    [(image, title, max_width, max_height)] = shown
    assert (image.size, title) == ((40, 20), expected)
    assert (max_width, max_height) == (1200, 800)


def test_heic_picture_from_an_iphone(project, shown, fake_server, make_image_bytes):
    data = make_image_bytes(size=(64, 32), image_format="HEIF")
    fake_server.files["Photos/IMG_0001.HEIC"] = (data, fake_server.files["Photos/a.png"][1])
    assert run(project(mode="name", name="IMG_0001.HEIC")) == 0
    assert shown[0][0].size == (64, 32)


def test_first_run_asks_for_everything_and_continues(tmp_path, fake_server, monkeypatch, capsys):
    replies = [fake_server.url, "p", "sam", "secret", "/Photos", "2", ""]
    monkeypatch.setattr("sys.stdin", io.StringIO("\n".join(replies) + "\n"))
    assert run(tmp_path, "--setup", "--no-display") == 0
    assert (tmp_path / "downloads" / "a.png").exists()
    # From now on nothing is asked: the input has ended, so a question would fail.
    assert run(tmp_path, "--no-display") == 0
    captured = capsys.readouterr()
    assert "secret" not in captured.out + captured.err


def test_first_run_without_a_terminal_says_what_to_do(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr("sys.stdin", io.StringIO(""))
    assert run(tmp_path, "--no-display") == 1
    assert "--setup" in capsys.readouterr().err
    assert list(tmp_path.iterdir()) == []


def test_setup_window_is_used_on_a_desktop(tmp_path, monkeypatch, capsys):
    calls = []
    monkeypatch.setattr(app, "run_setup", lambda *arguments: calls.append(arguments))
    assert run(tmp_path) == 1
    assert calls[0][-2:] == (True, False)
    assert "cancelled" in capsys.readouterr().err


def test_setup_can_be_opened_again(project, monkeypatch, shown):
    calls = []
    monkeypatch.setattr(app, "run_setup", lambda *arguments: calls.append(arguments) or True)
    assert run(project(), "--setup") == 0
    assert calls[0][-2:] == (True, True)
    assert len(shown) == 1


def test_version(capsys):
    with pytest.raises(SystemExit) as caught:
        app.main(["--version"])
    assert caught.value.code == 0
    assert capsys.readouterr().out.strip().endswith(VERSION)


def test_random_mode_starts_the_slideshow(project, shown, monkeypatch):
    started = []
    monkeypatch.setattr(app, "show_slideshow", lambda config, save: started.append((config, save)))
    folder = project(mode="random")
    assert run(folder) == 0
    [(config, save_folders)] = started
    assert config.folders == ("/Photos",)
    save_folders(("/Photos", "/Shared"))
    assert load_config(folder, {}).folders == ("/Photos", "/Shared")
    save_folders(("/Photos",))
    assert load_config(folder, {}).folders == ("/Photos",)
    assert run(folder, "--no-display") == 0
    assert len(started) == 1
    assert len(list((folder / "downloads").iterdir())) == 1
    assert shown == []


@pytest.mark.parametrize(
    "settings, message", [({"password": "wrong"}, "app password"), ({"folder": "/Nope"}, "/Nope")]
)
def test_slideshow_that_cannot_start_is_reported(project, capsys, settings, message):
    assert run(project(mode="random", **settings)) == 1
    assert message in capsys.readouterr().err


def test_no_display_option_skips_the_window(project, shown):
    folder = project()
    assert run(folder, "--no-display") == 0
    assert (folder / "downloads" / "a.png").exists()
    assert shown == []


@pytest.mark.parametrize(
    "settings, message",
    [
        ({"password": "wrong"}, "app password"),
        ({"folder": "/Nope"}, "/Nope"),
        ({"mode": "name", "name": "zebra.png"}, "zebra.png"),
        ({"url": "http://127.0.0.1:1"}, "Could not connect"),
        ({"mode": "best"}, "mode"),
    ],
)
def test_failures_are_readable_and_set_exit_code(project, shown, capsys, settings, message):
    assert run(project(**settings), "--no-display") == 1
    captured = capsys.readouterr()
    assert message in captured.err
    assert "Traceback" not in captured.err
    assert "wrong" not in captured.err


def test_folder_without_pictures(project, fake_server, capsys):
    for name in ("Photos/a.png", "Photos/b #1 été.png"):
        del fake_server.files[name]
    assert run(project(), "--no-display") == 1
    assert "No pictures" in capsys.readouterr().err


def test_corrupt_picture_is_reported_even_without_display(project, fake_server, capsys):
    fake_server.files["Photos/a.png"] = (b"garbage", fake_server.files["Photos/a.png"][1])
    assert run(project(), "--no-display") == 1
    assert "a.png" in capsys.readouterr().err


@pytest.fixture
def dialogs(monkeypatch):
    """Pretend to be the built exe, and collect its error dialogs."""
    dialogs = []
    monkeypatch.setattr(app.sys, "frozen", True, raising=False)
    monkeypatch.setattr(
        app, "show_error", lambda message, offer_setup: dialogs.append((message, offer_setup))
    )
    return dialogs


def test_exe_shows_errors_in_a_dialog(project, dialogs):
    """A double-clicked exe's console closes at once, so the message needs a window."""
    assert run(project(folder="/Nope")) == 1
    [(message, offer_setup)] = dialogs
    assert "/Nope" in message and offer_setup
    assert run(project(folder="/Nope"), "--no-display") == 1
    assert len(dialogs) == 1


def test_dialog_offers_setup_only_when_it_can_help(project, dialogs):
    assert run(project(url="http://127.0.0.1:1")) == 1
    assert dialogs[0][1] is False


def test_exe_opens_setup_from_the_error_dialog(project, dialogs, shown, monkeypatch):
    def fix(app_dir, *_):
        project(folder="/Photos")
        return True

    monkeypatch.setattr(app, "show_error", lambda *_, **__: True)
    monkeypatch.setattr(app, "run_setup", fix)
    assert run(project(folder="/Nope")) == 0
    assert len(shown) == 1
