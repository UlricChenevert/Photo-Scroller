from unittest.mock import MagicMock

from scripts.display import enable_high_dpi as module


def test_windows_sets_dpi_awareness(monkeypatch):
    ctypes = MagicMock()
    monkeypatch.setattr(module, "ctypes", ctypes)
    monkeypatch.setattr(module.sys, "platform", "win32")
    module.enable_high_dpi()
    ctypes.windll.shcore.SetProcessDpiAwareness.assert_called_once_with(1)


def test_other_systems_are_left_alone(monkeypatch):
    ctypes = MagicMock()
    monkeypatch.setattr(module, "ctypes", ctypes)
    monkeypatch.setattr(module.sys, "platform", "linux")
    module.enable_high_dpi()
    assert ctypes.mock_calls == []


def test_old_windows_without_the_function(monkeypatch):
    ctypes = MagicMock()
    ctypes.windll.shcore.SetProcessDpiAwareness.side_effect = OSError
    monkeypatch.setattr(module, "ctypes", ctypes)
    monkeypatch.setattr(module.sys, "platform", "win32")
    module.enable_high_dpi()
