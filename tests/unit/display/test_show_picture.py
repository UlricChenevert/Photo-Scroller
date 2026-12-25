import tkinter as tk
from unittest.mock import MagicMock

import pytest

from scripts.display import show_picture as module
from scripts.errors import DisplayError


def test_opens_the_window_and_waits(monkeypatch):
    calls = []
    window_class = MagicMock(side_effect=lambda *_: calls.append("window") or MagicMock())
    monkeypatch.setattr(module, "PictureWindow", window_class)
    monkeypatch.setattr(module, "enable_high_dpi", lambda: calls.append("dpi"))
    module.show_picture("image", "cat.png", 1200, 800)
    window_class.assert_called_once_with("image", "cat.png", 1200, 800)
    assert calls == ["dpi", "window"]  # Windows ignores the DPI setting once a window exists


def test_no_desktop_available(monkeypatch):
    monkeypatch.setattr(module, "PictureWindow", MagicMock(side_effect=tk.TclError("no display")))
    with pytest.raises(DisplayError, match="window"):
        module.show_picture("image", "cat.png", 1200, 800)
