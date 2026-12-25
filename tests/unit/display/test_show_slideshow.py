import tkinter as tk
from unittest.mock import MagicMock

import pytest

from scripts.display import show_slideshow as module
from scripts.errors import DisplayError


def test_loads_a_picture_while_the_window_is_open(monkeypatch, server_config):
    workers = []

    def open_window(worker, *sizes):
        workers.append(worker)
        assert sizes == (800, 600, 8)
        window = MagicMock()
        window.window.mainloop = lambda: worker.events.get(timeout=5)
        return window

    monkeypatch.setattr(module, "SlideshowWindow", open_window)
    module.show_slideshow(server_config())
    assert not workers[0]._thread.is_alive()


def test_no_desktop_available(monkeypatch, server_config):
    monkeypatch.setattr(module, "SlideshowWindow", MagicMock(side_effect=tk.TclError("no display")))
    with pytest.raises(DisplayError, match="window"):
        module.show_slideshow(server_config())
