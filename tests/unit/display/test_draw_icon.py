import pytest
from PIL import ImageOps

from scripts.display.draw_icon import ICONS, draw_icon


@pytest.mark.parametrize("name", ICONS)
def test_draws_in_the_color_on_a_transparent_background(name):
    icon = draw_icon(name, 24, "#3366cc")
    assert (icon.mode, icon.size) == ("RGBA", (24, 24))
    assert icon.getpixel((0, 0))[3] == 0
    assert (0x33, 0x66, 0xCC, 255) in [color for _, color in icon.getcolors(24 * 24)]


def test_every_icon_is_different():
    assert len({draw_icon(name, 24, "white").tobytes() for name in ICONS}) == len(ICONS)


def test_previous_mirrors_next():
    mirrored = ImageOps.mirror(draw_icon("next", 24, "white"))
    assert draw_icon("previous", 24, "white").tobytes() == mirrored.tobytes()
