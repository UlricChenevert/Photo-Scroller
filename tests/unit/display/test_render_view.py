from PIL import Image

from scripts.display.render_view import render_view
from scripts.display.view_state import ViewState


def two_colors():
    image = Image.new("RGB", (400, 200), "red")
    image.paste("blue", (200, 0, 400, 200))
    return image


def test_fitted_picture_shows_everything():
    rendered, offset = render_view(two_colors(), ViewState((400, 200), (100, 100)))
    assert (rendered.size, offset) == ((100, 50), (0, 25))
    assert rendered.getpixel((5, 25)) == (255, 0, 0)
    assert rendered.getpixel((95, 25)) == (0, 0, 255)


def test_zoomed_picture_shows_only_the_visible_part():
    view = ViewState((400, 200), (100, 50))
    view.zoom_by(4)
    view.pan(9999, 0)
    rendered, offset = render_view(two_colors(), view)
    assert (rendered.size, offset) == ((100, 50), (0, 0))
    assert rendered.getpixel((90, 25)) == (255, 0, 0)
