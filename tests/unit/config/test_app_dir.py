import sys
from pathlib import Path

import pytest

from scripts.config.app_dir import get_app_dir


@pytest.fixture
def installed(monkeypatch, tmp_path):
    """Pretend to be a built program on the given system; returns its folder."""

    def pretend(platform):
        folder = tmp_path / "program"
        folder.mkdir()
        monkeypatch.setattr(sys, "frozen", True, raising=False)
        monkeypatch.setattr(sys, "executable", str(folder / "photo-scroller"))
        monkeypatch.setattr(sys, "platform", platform)
        monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
        monkeypatch.setattr(Path, "home", lambda: tmp_path / "home")
        return folder.resolve()

    return pretend


def test_uses_project_folder_when_run_from_source():
    assert get_app_dir() == Path(__file__).resolve().parents[3]


def test_windows_exe_uses_its_own_folder(installed):
    folder = installed("win32")
    assert get_app_dir() == folder


def test_linux_program_uses_the_users_config_folder(installed, tmp_path):
    installed("linux")
    assert get_app_dir() == tmp_path / "home" / ".config" / "photo-scroller"


def test_linux_honours_xdg_config_home(installed, tmp_path, monkeypatch):
    installed("linux")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    assert get_app_dir() == tmp_path / "xdg" / "photo-scroller"


def test_linux_ignores_relative_xdg_config_home(installed, tmp_path, monkeypatch):
    installed("linux")
    monkeypatch.setenv("XDG_CONFIG_HOME", "relative")
    assert get_app_dir() == tmp_path / "home" / ".config" / "photo-scroller"


def test_linux_config_beside_the_program_wins(installed):
    folder = installed("linux")
    (folder / "config.toml").touch()
    assert get_app_dir() == folder
