import tkinter as tk
from unittest.mock import MagicMock

import pytest

from scripts.display import show_slideshow as module
from scripts.errors import DisplayError


def test_loads_a_picture_while_the_window_is_open(monkeypatch, server_config):
    workers, windows = [], []

    def open_window(worker, *sizes, save_folders):
        workers.append(worker)
        assert sizes == (800, 600, 8)
        windows.append(window := MagicMock())
        window.window.mainloop = lambda: worker.events.get(timeout=5)
        return window

    monkeypatch.setattr(module, "SlideshowWindow", open_window)
    module.show_slideshow(server_config(), print)
    windows[0].background.restore.assert_called_once_with()
    assert not workers[0]._thread.is_alive()


def test_no_desktop_available(monkeypatch, server_config):
    monkeypatch.setattr(module, "SlideshowWindow", MagicMock(side_effect=tk.TclError("no display")))
    with pytest.raises(DisplayError, match="window"):
        module.show_slideshow(server_config(), print)
