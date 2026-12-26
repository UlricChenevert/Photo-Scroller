"""Drives a real window with a stand-in worker; skipped where there is no desktop."""
import queue
import time
from unittest.mock import MagicMock

import pytest
from PIL import Image

from scripts.display.slideshow_window import SlideshowWindow
from scripts.pictures.picture_pool import PicturePool
from scripts.slideshow.slideshow_worker import Event
from tests.open_window import OFF_SCREEN, open_window


@pytest.fixture
def viewer():
    worker = MagicMock(events=queue.Queue(), pool=PicturePool("/Photos"))
    viewer = open_window(lambda: SlideshowWindow(worker, 700, 400, seconds_per_picture=0.1))
    viewer.window.geometry(OFF_SCREEN)
    viewer.window.update()
    yield viewer
    viewer.window.destroy()


def run(viewer, seconds=0.3):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        viewer.window.update()
        time.sleep(0.01)


def deliver(viewer, selected="/Photos", path="/Photos/2026/cat.png"):
    viewer.worker.events.put(Event("picture", selected, path, Image.new("RGB", (400, 200), "red")))
    run(viewer, 0.08)


def choose(viewer, folder):
    viewer.folder_list.set(folder)
    viewer.folder_list.event_generate("<<ComboboxSelected>>")
    viewer.window.update()


def test_shows_the_picture_then_asks_for_one_more(viewer):
    deliver(viewer)
    assert viewer.image.size == (400, 200)
    assert "cat.png" in viewer.window.title()
    assert viewer.status.cget("text") == "/Photos/2026/cat.png"
    run(viewer)
    viewer.worker.next.assert_called_once_with()


def test_starts_at_the_base_folder_and_offers_new_ones(viewer):
    assert viewer.folder_list.get() == "/Photos"
    viewer.worker.events.put(Event("folders", "/Photos", ["/Photos", "/Photos/2026"]))
    run(viewer, 0.1)
    assert viewer.folder_list.cget("values") == ("/Photos", "/Photos/2026")
    assert viewer.folder_list.get() == "/Photos"


def test_choosing_a_folder_ignores_pictures_from_the_old_one(viewer):
    choose(viewer, "/Photos/2026")
    viewer.worker.select.assert_called_once_with("/Photos/2026")
    deliver(viewer, selected="/Photos")
    assert viewer.status.cget("text") == "Loading..."
    deliver(viewer, selected="/Photos/2026")
    assert viewer.status.cget("text") == "/Photos/2026/cat.png"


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
    viewer.worker.events.put(Event("empty", "/Photos"))
    run(viewer, 0.1)
    assert "No pictures found in /Photos" in viewer.status.cget("text")
    viewer.worker.events.put(Event("error", "/Photos", "Could not connect"))
    run(viewer, 0.1)
    assert viewer.status.cget("text") == "Could not connect"


def test_clicks_on_the_toolbar_do_not_reach_the_picture(viewer):
    viewer.status.event_generate("<ButtonPress-1>", x=5, y=5)
    assert viewer._drag_from == (0, 0)

def test_problems_bring_hidden_controls_back(viewer):
    for event in (Event("error", "/Photos", "Could not connect"), Event("empty", "/Photos")):
        viewer.auto_hide.hide_now()
        assert not viewer.controls.winfo_manager()
        viewer.worker.events.put(event)
        run(viewer, 0.1)
        assert viewer.controls.winfo_ismapped()


def test_new_pictures_leave_hidden_controls_hidden(viewer):
    viewer.auto_hide.hide_now()
    deliver(viewer)
    assert not viewer.controls.winfo_ismapped()


def test_controls_stay_while_the_folder_list_is_open(viewer):
    assert not viewer.controls_busy()
    viewer.window.tk.call("ttk::combobox::Post", viewer.folder_list)
    viewer.window.update()
    assert viewer.controls_busy()
    viewer.window.tk.call("ttk::combobox::Unpost", viewer.folder_list)


def test_hiding_takes_the_keyboard_away_from_the_folder_list(viewer):
    """Otherwise the arrow keys would change the folder unseen."""
    viewer.window.focus_force()
    viewer.folder_list.focus_set()
    viewer.window.update()
    viewer.auto_hide.hide_now()
    viewer.window.update()
    assert viewer.window.focus_get() == viewer.canvas


def test_controls_fit_a_small_window(viewer):
    viewer.window.geometry("320x240")
    viewer.window.update()
    edges = []
    for widget in (viewer.folder_list, viewer.previous_button, viewer.pause_button,
                   viewer.next_button, viewer.fullscreen_button):
        left = widget.winfo_rootx() - viewer.window.winfo_rootx()
        edges += [left, left + widget.winfo_width()]
    assert edges == sorted(edges)
    assert edges[0] >= 0 and edges[-1] <= 320
