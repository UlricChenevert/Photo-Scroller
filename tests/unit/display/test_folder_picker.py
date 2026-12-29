"""Drives the real dialog; skipped where there is no desktop."""
import tkinter as tk

import pytest

from scripts.display.control_theme import apply_control_theme
from scripts.display.folder_picker import FolderPicker
from tests.open_window import OFF_SCREEN, open_window

SERVER = {
    "/": ["/Photos", "/Shared"],
    "/Photos": ["/Photos/2025", "/Photos/2026"],
    "/Shared": [],
}


@pytest.fixture
def parent():
    window = open_window(tk.Tk)
    window.geometry("600x400" + OFF_SCREEN)
    apply_control_theme(window)
    window.update()
    yield window
    window.destroy()


@pytest.fixture
def pick(parent):
    def build(*selected, server=SERVER):
        asked, done, closed = [], [], []
        picker = FolderPicker(
            parent, selected, asked.append, done.append, lambda: closed.append(True)
        )
        picker.asked, picker.done, picker.closed = asked, done, closed
        while asked:
            folder = asked.pop(0)
            picker.add_subfolders(folder, server.get(folder))
        picker.window.update()
        return picker

    return build


def test_chooses_several_folders(pick):
    picker = pick("/Photos")
    assert picker.tree.get_children("/") == ("/Photos", "/Shared")
    picker.toggle("/Shared")
    assert picker.done_button.cget("text") == "Play 2 folders"
    picker.done_button.invoke()
    assert (picker.done, picker.closed) == ([("/Photos", "/Shared")], [True])


def test_a_real_click_toggles(pick):
    picker = pick("/Photos")
    x, y, _, height = picker.tree.bbox("/Shared")
    picker.tree.event_generate("<ButtonPress-1>", x=x + 60, y=y + height // 2)
    picker.tree.event_generate("<ButtonRelease-1>", x=x + 60, y=y + height // 2)
    assert picker.chosen == {"/Photos", "/Shared"}


def test_subfolders_belong_to_their_folder(pick):
    picker = pick("/Photos/2026")  # opens the folders above it
    assert picker.state_of("/Photos/2026") == "chosen"
    picker.toggle("/Photos")
    assert picker.chosen == {"/Photos"}
    assert picker.state_of("/Photos/2026") == "included"
    picker.toggle("/Photos/2026")
    assert picker.chosen == {"/Photos"}
    assert "/Photos is chosen" in picker.hint.cget("text")


def test_needs_at_least_one_folder(pick):
    picker = pick("/Photos")
    picker.toggle("/Photos")
    picker.done_button.invoke()
    assert picker.done == []


def test_missing_folder_can_be_unchecked(pick):
    picker = pick("/Photos", "/Gone")
    assert "not found" in picker.tree.item("/Gone", "text")
    picker.toggle("/Gone")
    assert picker.chosen == {"/Photos"}


def test_opening_a_folder_fetches_it_once_and_can_be_retried(pick):
    picker = pick("/Shared")
    picker.tree.focus("/Photos")
    picker.tree.event_generate("<<TreeviewOpen>>")
    picker.tree.event_generate("<<TreeviewOpen>>")
    assert picker.asked == ["/Photos"]
    picker.add_subfolders("/Photos", None)
    assert "Could not open /Photos" in picker.hint.cget("text")
    picker.tree.event_generate("<<TreeviewOpen>>")
    assert picker.asked == ["/Photos"] * 2
    picker.add_subfolders("/Photos", SERVER["/Photos"])
    assert picker.tree.get_children("/Photos") == ("/Photos/2025", "/Photos/2026")
    picker.toggle("loading:/Photos/2025")
    assert picker.chosen == {"/Shared"}


def test_escape_changes_nothing(pick):
    picker = pick("/Photos")
    picker.window.focus_force()
    picker.window.event_generate("<Escape>")
    assert (picker.done, picker.closed) == ([], [True])
