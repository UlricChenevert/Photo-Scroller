"""Drives a real window with generated events; skipped where there is no desktop."""
import time
import tkinter as tk

import pytest

from scripts.display.auto_hide import AutoHide
from tests.open_window import OFF_SCREEN, open_window


@pytest.fixture
def window():
    window = open_window(tk.Tk)
    window.geometry("300x200" + OFF_SCREEN)
    window.update()
    yield window
    window.destroy()


@pytest.fixture
def start(window):
    """Start an AutoHide and return it with the list of calls that it made."""

    def build(is_busy=lambda: False, milliseconds=150):
        calls = []
        auto_hide = AutoHide(
            window,
            milliseconds,
            show=lambda: calls.append("show"),
            hide=lambda: calls.append("hide"),
            is_busy=is_busy,
        )
        return auto_hide, calls

    return build


def run(window, seconds):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        window.update()
        time.sleep(0.01)


def run_until_hidden(window, calls):
    end = time.monotonic() + 5
    while calls != ["hide"] and time.monotonic() < end:
        run(window, 0.02)
    assert calls == ["hide"]


def test_hides_once_after_the_idle_time(window, start):
    _, calls = start()
    run(window, 0.05)
    assert calls == []
    run(window, 0.4)
    assert calls == ["hide"]


def test_movement_restarts_the_idle_time(window, start):
    _, calls = start(milliseconds=300)
    for x in range(10, 60, 10):
        window.event_generate("<Motion>", x=x, y=10)
        run(window, 0.1)
    assert calls == []


@pytest.mark.parametrize(
    "event, options",
    [
        ("<Motion>", {"x": 50, "y": 60}),
        ("<ButtonPress-1>", {"x": 50, "y": 60}),
        ("<KeyPress-a>", {}),
    ],
)
def test_activity_shows_the_controls_again(window, start, event, options):
    _, calls = start()
    run_until_hidden(window, calls)
    window.focus_force()
    window.event_generate(event, **options)
    assert calls == ["hide", "show"]


def test_a_resting_pointer_does_not_count_as_movement(window, start):
    """Windows reports a motion when something under the pointer disappears."""
    _, calls = start()
    window.event_generate("<Motion>", x=50, y=60)
    run_until_hidden(window, calls)
    window.event_generate("<Motion>", x=50, y=60)
    assert calls == ["hide"]


def test_waits_while_the_controls_are_in_use(window, start):
    busy = [True]
    _, calls = start(is_busy=lambda: busy[0])
    run(window, 0.4)
    assert calls == []
    busy[0] = False
    run_until_hidden(window, calls)
