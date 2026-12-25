"""Drives a real window with generated events; skipped where there is no desktop."""
import time
import tkinter as tk

import pytest

from scripts.display.tooltip import Tooltip


@pytest.fixture
def button():
    try:
        window = tk.Tk()
    except tk.TclError as error:
        pytest.skip(f"no desktop: {error}")
    window.geometry("300x200")
    button = tk.Button(window, text="x")
    button.place(relx=1, rely=1, anchor="se")  # in the corner, where a tip could be cut off
    window.update()
    yield button
    window.destroy()


def run(button, seconds=0.1):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        button.update()
        time.sleep(0.01)


def test_names_the_button_inside_the_window(button):
    tooltip = Tooltip(button, "Full screen (F11)", milliseconds=20)
    button.event_generate("<Enter>")
    run(button)
    tip = tooltip.tip
    assert tip.cget("text") == "Full screen (F11)"
    assert tip.winfo_ismapped()
    assert tip.winfo_x() + tip.winfo_width() <= 300
    assert tip.winfo_y() + tip.winfo_height() <= button.winfo_y()


@pytest.mark.parametrize("event", ["<Leave>", "<ButtonPress-1>", "<Unmap>"])
def test_disappears(button, event):
    tooltip = Tooltip(button, "Next", milliseconds=20)
    button.event_generate("<Enter>")
    run(button)
    if event == "<Unmap>":
        button.place_forget()
    else:
        button.event_generate(event)
    run(button)
    assert tooltip.tip is None


def test_does_not_appear_after_a_quick_pass(button):
    tooltip = Tooltip(button, "Next", milliseconds=50)
    button.event_generate("<Enter>")
    button.event_generate("<Leave>")
    run(button, 0.15)
    assert tooltip.tip is None
