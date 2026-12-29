import gc

import pytest

from scripts.display import desktop_background


@pytest.fixture(autouse=True)
def free_closed_windows():
    """Free each test's windows in this thread.

    Python could otherwise free them later in another test's server thread, where deleting each
    Tkinter picture waits a second for this one, long enough for that test to time out.
    """
    yield
    gc.collect()


@pytest.fixture(autouse=True)
def wallpaper(monkeypatch):
    """Stand-in for the desktop background, so that tests never change the real one."""
    shown = ["C:\\original.jpg"]
    monkeypatch.setattr(desktop_background, "_get_wallpaper", lambda: shown[-1])
    monkeypatch.setattr(desktop_background, "_set_wallpaper", shown.append)
    return shown
