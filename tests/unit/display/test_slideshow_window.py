"""Drives a real window with a stand-in worker; skipped where there is no desktop."""
import queue
import sys
import time
from unittest.mock import MagicMock

import pytest
from PIL import Image

from scripts.display import desktop_background
from scripts.display.slideshow_window import SlideshowWindow
from scripts.errors import ConfigError, DisplayError
from scripts.pictures.picture_pool import PicturePool
from scripts.slideshow.slideshow_worker import Event
from tests.open_window import OFF_SCREEN, open_window


@pytest.fixture
def viewer():
    worker = MagicMock(events=queue.Queue(), pool=PicturePool(["/Photos"]))
    saved = []
    viewer = open_window(lambda: SlideshowWindow(worker, 700, 400, 0.1, saved.append))
    viewer.saved = saved
    viewer.window.geometry(OFF_SCREEN)
    viewer.window.update()
    yield viewer
    viewer.window.destroy()


def run(viewer, seconds=0.3):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        viewer.window.update()
        time.sleep(0.01)


def deliver(viewer, selected=("/Photos",), path="/Photos/2026/cat.png"):
    viewer.worker.events.put(Event("picture", selected, path, Image.new("RGB", (400, 200), "red")))
    run(viewer, 0.08)


def test_shows_the_picture_then_asks_for_one_more(viewer):
    deliver(viewer)
    assert viewer.image.size == (400, 200)
    assert "cat.png" in viewer.window.title()
    assert viewer.status.cget("text") == "/Photos/2026/cat.png"
    run(viewer)
    viewer.worker.next.assert_called_once_with()


def test_choosing_folders_ignores_pictures_from_the_old_ones(viewer):
    viewer.folder_button.invoke()
    viewer.worker.list_subfolders.assert_called_once_with("/")
    viewer.worker.events.put(Event("subfolders", ("/Photos",), ("/", ["/Photos", "/Shared"])))
    run(viewer, 0.1)
    viewer.dialog.toggle("/Shared")
    viewer.dialog.done_button.invoke()
    both = ("/Photos", "/Shared")
    viewer.worker.select.assert_called_once_with(both)
    assert viewer.saved == [both]
    assert "2 folders" in viewer.folder_button.cget("text")
    deliver(viewer)
    assert viewer.status.cget("text") == "Loading..."
    deliver(viewer, selected=both, path="/Shared/dog.png")
    assert viewer.status.cget("text") == "/Shared/dog.png"


def test_choosing_the_same_folders_changes_nothing(viewer):
    viewer.choose_folders()
    viewer.dialog.done_button.invoke()
    viewer.worker.select.assert_not_called()
    assert viewer.saved == [] and viewer.dialog is None


def test_folders_that_cannot_be_saved_still_play(viewer, monkeypatch):
    def fail(_folders):
        raise ConfigError("disk full")

    monkeypatch.setattr(viewer, "_save_folders", fail)
    viewer._play_from(("/Shared",))
    viewer.worker.select.assert_called_once_with(("/Shared",))
    assert "disk full" in viewer.status.cget("text")


def test_pause_and_resume(viewer):
    viewer.toggle_pause()
    deliver(viewer)
    run(viewer)
    viewer.worker.next.assert_not_called()
    viewer.toggle_pause()
    run(viewer)
    viewer.worker.next.assert_called_once_with()


def test_waits_while_zoomed_in(viewer):
    deliver(viewer)
    viewer.view.zoom_by(2)
    run(viewer)
    viewer.worker.next.assert_not_called()


def test_keys(viewer):
    viewer.window.focus_force()
    viewer.window.event_generate("<Right>")
    viewer.worker.next.assert_called_once_with()
    viewer.window.event_generate("<Left>")
    viewer.worker.previous.assert_called_once_with()
    viewer.window.event_generate("<space>")
    assert viewer.paused


def test_empty_folder_and_errors_are_explained(viewer):
    viewer.worker.events.put(Event("empty", ("/Photos",)))
    run(viewer, 0.1)
    assert "No pictures found in /Photos" in viewer.status.cget("text")
    viewer.worker.events.put(Event("error", ("/Photos",), "Could not connect"))
    run(viewer, 0.1)
    assert viewer.status.cget("text") == "Could not connect"


def test_clicks_on_the_toolbar_do_not_reach_the_picture(viewer):
    viewer.status.event_generate("<ButtonPress-1>", x=5, y=5)
    assert viewer._drag_from == (0, 0)

def test_problems_bring_hidden_controls_back(viewer):
    for event in (Event("error", ("/Photos",), "Could not connect"), Event("empty", ("/Photos",))):
        viewer.auto_hide.hide_now()
        assert not viewer.controls.winfo_manager()
        viewer.worker.events.put(event)
        run(viewer, 0.1)
        assert viewer.controls.winfo_ismapped()


def test_new_pictures_leave_hidden_controls_hidden(viewer):
    viewer.auto_hide.hide_now()
    deliver(viewer)
    assert not viewer.controls.winfo_ismapped()


def test_deleting_asks_first(viewer):
    viewer.toggle_pause()
    viewer.window.focus_force()
    viewer.window.event_generate("<Delete>")
    assert viewer.dialog is None  # nothing on screen yet
    deliver(viewer)
    viewer.trash_button.invoke()
    assert viewer.controls_busy()
    viewer.dialog.close()
    viewer.worker.delete.assert_not_called()
    viewer.window.event_generate("<Delete>")
    viewer.dialog.window.event_generate("<Return>")
    viewer.worker.delete.assert_called_once_with("/Photos/2026/cat.png")
    viewer.ask_to_delete()
    assert viewer.dialog is None  # already on its way
    viewer.worker.events.put(Event("delete_failed", ("/Photos",), "Could not delete cat.png"))
    run(viewer, 0.1)
    assert viewer.status.cget("text") == "Could not delete cat.png"
    viewer.ask_to_delete()
    assert viewer.dialog


def test_deletes_the_picture_that_was_asked_about(viewer):
    """Even if a picture that was already loading arrives while the question is open."""
    viewer.toggle_pause()
    deliver(viewer)
    viewer.ask_to_delete()
    deliver(viewer, path="/Photos/dog.png")
    viewer.dialog.delete_button.invoke()
    viewer.worker.delete.assert_called_once_with("/Photos/2026/cat.png")
    viewer.worker.events.put(Event("deleted", ("/Photos",), "/Photos/2026/cat.png"))
    run(viewer, 0.1)
    assert viewer.status.cget("text") == "/Photos/dog.png"


def test_waits_while_a_question_is_open(viewer):
    deliver(viewer)
    viewer.ask_to_delete()
    run(viewer)
    viewer.worker.next.assert_not_called()
    viewer.dialog.close()
    run(viewer)
    viewer.worker.next.assert_called_once_with()


@pytest.mark.skipif(sys.platform != "win32", reason="desktop mode is for Windows")
def test_desktop_mode(viewer, wallpaper):
    viewer.enter_desktop()
    assert not viewer.on_desktop  # nothing to show yet
    deliver(viewer)
    viewer.view.zoom_by(2)
    viewer.toggle_pause()
    viewer.toggle_fullscreen()
    viewer.desktop_button.invoke()
    run(viewer)
    assert viewer.window.state() == "iconic"
    assert viewer.on_desktop and not viewer.paused and viewer.view.zoom == 1
    viewer.worker.next.assert_called_once_with()  # keeps playing
    before = wallpaper[-1]
    deliver(viewer, path="/Photos/dog.png")
    assert wallpaper[-1] != before
    viewer.window.deiconify()
    run(viewer, 0.1)
    assert not viewer.on_desktop
    assert wallpaper[-1] == wallpaper[0]


def test_desktop_mode_that_is_not_allowed(viewer, monkeypatch):
    def refuse(_path):
        raise DisplayError("Windows did not allow it")

    monkeypatch.setattr(desktop_background, "_set_wallpaper", refuse)
    deliver(viewer)
    viewer.enter_desktop()
    assert viewer.window.state() != "iconic"
    assert viewer.status.cget("text") == "Windows did not allow it"


def test_controls_fit_the_smallest_window(viewer):
    viewer.window.geometry("{}x{}".format(*viewer.window.minsize()))
    viewer.window.update()
    edges = []
    for widget in (viewer.folder_button, viewer.previous_button, viewer.pause_button,
                   viewer.next_button, viewer.trash_button, viewer.fullscreen_button):
        left = widget.winfo_rootx() - viewer.window.winfo_rootx()
        edges += [left, left + widget.winfo_width()]
    assert edges == sorted(edges)
    assert edges[0] >= 0 and edges[-1] <= viewer.window.minsize()[0]
