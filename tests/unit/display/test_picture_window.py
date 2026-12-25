"""Drives a real window with generated events; skipped where there is no desktop."""
import tkinter as tk

import pytest
from PIL import Image

from scripts.display.picture_window import PictureWindow


@pytest.fixture
def viewer():
    try:
        viewer = PictureWindow(Image.new("RGB", (4000, 2000), "red"), "cat.png", 600, 400)
    except tk.TclError as error:
        pytest.skip(f"no desktop: {error}")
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
