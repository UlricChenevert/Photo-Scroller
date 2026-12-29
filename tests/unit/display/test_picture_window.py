"""Drives a real window with generated events; skipped where there is no desktop."""
import sys
import time
import tkinter as tk

import pytest
from PIL import Image

from scripts.display.picture_window import HIDE_MILLISECONDS, PictureWindow
from tests.open_window import OFF_SCREEN, open_window


@pytest.fixture
def viewer():
    image = Image.new("RGB", (4000, 2000), "red")
    viewer = open_window(lambda: PictureWindow(image, "cat.png", 600, 400))
    viewer.window.geometry(OFF_SCREEN)
    viewer.window.update()
    yield viewer
    try:
        viewer.window.destroy()
    except tk.TclError:
        pass  # the test closed it


def test_opens_at_the_picture_shape_with_title(viewer):
    assert (viewer.canvas.winfo_width(), viewer.canvas.winfo_height()) == (600, 300)
    assert "cat.png" in viewer.window.title()
    assert viewer.photo.width() == 600


def test_picture_follows_the_window_size(viewer):
    viewer.window.geometry("400x350")
    viewer.window.update()
    assert (viewer.photo.width(), viewer.photo.height()) == (400, 200)
    assert viewer.canvas.coords(viewer.item) == [0, 75]


@pytest.mark.parametrize(
    "event, options",
    [("<MouseWheel>", {"delta": 120}), ("<Button-4>", {}), ("<plus>", {}), ("<equal>", {})],
)
def test_zoom_in(viewer, event, options):
    viewer.window.focus_force()
    viewer.window.event_generate(event, x=300, y=150, **options)
    viewer.window.update()
    assert viewer.view.zoom == pytest.approx(1.25)
    assert viewer.photo.width() == 600


@pytest.mark.parametrize(
    "event, options", [("<MouseWheel>", {"delta": -120}), ("<Button-5>", {}), ("<minus>", {})]
)
def test_zoom_out(viewer, event, options):
    viewer.view.zoom_by(4)
    viewer.window.focus_force()
    viewer.window.event_generate(event, x=300, y=150, **options)
    assert viewer.view.zoom == pytest.approx(3.2)


def test_drag_pans(viewer):
    viewer.view.zoom_by(4)
    left = viewer.view.visible()[0][0]
    viewer.window.event_generate("<ButtonPress-1>", x=300, y=150)
    viewer.window.event_generate("<B1-Motion>", x=360, y=150)
    assert viewer.view.visible()[0][0] == pytest.approx(left - 60 / viewer.view.scale)


def test_zero_key_returns_to_fit(viewer):
    viewer.view.zoom_by(4)
    viewer.window.focus_force()
    viewer.window.event_generate("<Key-0>")
    assert viewer.view.zoom == 1


def test_many_events_cause_one_redraw(viewer, monkeypatch):
    redraws = []
    monkeypatch.setattr(viewer, "redraw", lambda: redraws.append(1))
    for _ in range(20):
        viewer.window.event_generate("<Button-4>", x=300, y=150)
    viewer.window.update_idletasks()
    assert len(redraws) <= 1


def test_escape_closes(viewer):
    viewer.window.focus_force()
    viewer.window.event_generate("<Escape>")
    with pytest.raises(tk.TclError):
        viewer.window.winfo_width()

def wait_for_fullscreen(viewer):
    """On Linux the window manager does the switching, and a bare test screen has none."""
    end = time.monotonic() + 2
    viewer.window.update()
    while not viewer.fullscreen and time.monotonic() < end:
        time.sleep(0.02)
        viewer.window.update()
    if not viewer.fullscreen and sys.platform != "win32":
        pytest.skip("no window manager that can do full screen")
    assert viewer.fullscreen


def test_fullscreen_button_and_key(viewer):
    viewer.window.geometry("+50+50")  # so that it fills the main screen
    viewer.window.update()
    assert not viewer.fullscreen
    viewer.fullscreen_button.invoke()
    wait_for_fullscreen(viewer)
    assert viewer.fullscreen
    screen = (viewer.window.winfo_screenwidth(), viewer.window.winfo_screenheight())
    assert (viewer.canvas.winfo_width(), viewer.canvas.winfo_height()) == screen
    assert "Exit" in viewer.fullscreen_button.tooltip.text
    viewer.window.focus_force()
    viewer.window.event_generate("<F11>")
    viewer.window.update()
    assert not viewer.fullscreen
    assert "Exit" not in viewer.fullscreen_button.tooltip.text


def test_escape_leaves_fullscreen_before_closing(viewer):
    viewer.toggle_fullscreen()
    wait_for_fullscreen(viewer)
    viewer.window.focus_force()
    viewer.window.event_generate("<Escape>")
    viewer.window.update()
    assert not viewer.fullscreen
    assert viewer.window.winfo_exists()


def test_controls_hide_after_ten_seconds():
    assert HIDE_MILLISECONDS == 10_000


def test_hiding_the_controls_leaves_the_picture_alone(viewer):
    assert viewer.controls.winfo_ismapped()
    size = viewer.canvas.winfo_width(), viewer.canvas.winfo_height()
    viewer.auto_hide.hide_now()
    viewer.window.update()
    assert not viewer.controls.winfo_ismapped()
    assert (viewer.canvas.winfo_width(), viewer.canvas.winfo_height()) == size
    viewer.window.event_generate("<Motion>", x=31, y=17)
    viewer.window.update()
    assert viewer.controls.winfo_ismapped()


def test_the_pointer_hides_too_but_only_in_fullscreen(viewer):
    viewer.auto_hide.hide_now()
    assert str(viewer.canvas.cget("cursor")) == ""
    viewer.toggle_fullscreen()
    wait_for_fullscreen(viewer)
    assert viewer.controls.winfo_manager() == "place"
    viewer.auto_hide.hide_now()
    assert str(viewer.canvas.cget("cursor")) == "none"
    viewer.auto_hide.wake()
    assert str(viewer.canvas.cget("cursor")) == ""


def test_clicks_on_the_controls_do_not_reach_the_picture(viewer):
    for widget in (viewer.controls, viewer.fullscreen_button, viewer.controls.status):
        widget.event_generate("<ButtonPress-1>", x=5, y=5)
        assert viewer._drag_from == (0, 0)
