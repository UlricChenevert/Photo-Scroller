from pathlib import Path

import pytest
from PIL import Image

from scripts.display import desktop_background as module
from scripts.display.desktop_background import DesktopBackground
from scripts.errors import DisplayError

RED = Image.new("RGB", (100, 100), "red")


def test_fills_the_screen_around_the_picture(wallpaper):
    background = DesktopBackground()
    background.show(RED, (300, 200))
    with Image.open(wallpaper[-1]) as shown:
        assert shown.size == (300, 200)
        assert shown.getpixel((150, 100)) == (255, 0, 0)
        assert shown.getpixel((10, 100)) == (0, 0, 0)
    background.restore()


def test_restores_the_original_and_cleans_up(wallpaper):
    background = DesktopBackground()
    for _ in range(3):
        background.show(RED, (30, 20))
    assert len(set(wallpaper[-2:])) == 2  # Windows ignores the same name twice in a row
    folder = Path(wallpaper[-1]).parent
    background.restore()
    assert wallpaper[-1] == "C:\\original.jpg"
    assert not folder.exists()
    background.restore()
    assert wallpaper.count("C:\\original.jpg") == 2


def test_keeps_a_background_that_the_user_picked_meanwhile(wallpaper):
    background = DesktopBackground()
    background.show(RED, (30, 20))
    wallpaper.append("C:\\new.jpg")
    background.restore()
    assert wallpaper[-1] == "C:\\new.jpg"


def test_refusal(monkeypatch):
    def refuse(_path):
        raise DisplayError("not allowed")

    monkeypatch.setattr(module, "_set_wallpaper", refuse)
    background = DesktopBackground()
    with pytest.raises(DisplayError):
        background.show(RED, (30, 20))
    background.restore()
