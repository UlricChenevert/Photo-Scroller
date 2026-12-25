import pytest

from scripts.display.view_state import ViewState


def image_point(view, x, y):
    """Which picture coordinate is drawn at window position (x, y)."""
    (left, top, _, _), (offset_x, offset_y), _ = view.visible()
    return left + (x - offset_x) / view.scale, top + (y - offset_y) / view.scale


@pytest.mark.parametrize(
    "window, size, offset",
    [
        ((100, 100), (100, 50), (0, 25)),  # wide picture: bars above and below
        ((400, 50), (100, 50), (150, 0)),  # wide window: bars left and right
        ((800, 400), (800, 400), (0, 0)),  # larger window: picture grows
    ],
)
def test_whole_picture_fits_and_is_centered(window, size, offset):
    assert ViewState((400, 200), window).visible() == ((0, 0, 400, 200), offset, size)


def test_resizing_refits_the_picture():
    view = ViewState((400, 200), (100, 100))
    view.resize(200, 100)
    assert view.visible()[2] == (200, 100)


def test_zoom_keeps_the_point_under_the_cursor():
    view = ViewState((4000, 2000), (400, 200))
    before = image_point(view, 300, 50)
    view.zoom_by(3, 300, 50)
    assert view.zoom == 3
    assert image_point(view, 300, 50) == pytest.approx(before, abs=0.1)


def test_zoomed_picture_fills_the_window():
    view = ViewState((4000, 2000), (400, 200))
    view.zoom_by(4)
    box, offset, size = view.visible()
    assert box == (1500, 750, 2500, 1250)
    assert (offset, size) == ((0, 0), (400, 200))


def test_cannot_zoom_out_past_fit():
    view = ViewState((400, 200), (100, 100))
    view.zoom_by(0.1)
    assert view.zoom == 1


def test_zoom_in_has_a_limit():
    view = ViewState((4000, 2000), (400, 200))
    for _ in range(100):
        view.zoom_by(2)
    assert view.scale == pytest.approx(8)


def test_dragging_moves_the_picture_with_the_mouse():
    view = ViewState((4000, 2000), (400, 200))
    view.zoom_by(4)
    grabbed = image_point(view, 200, 100)
    view.pan(30, -20)
    assert image_point(view, 230, 80) == pytest.approx(grabbed, abs=0.1)


def test_dragging_stops_at_the_edges():
    view = ViewState((4000, 2000), (400, 200))
    view.zoom_by(4)
    view.pan(99999, 99999)
    assert view.visible()[0][:2] == (0, 0)
    view.pan(-99999, -99999)
    assert view.visible()[0][2:] == (4000, 2000)


def test_fitted_picture_cannot_be_dragged():
    view = ViewState((400, 200), (100, 100))
    before = view.visible()
    view.pan(50, 50)
    assert view.visible() == before


def test_reset_returns_to_fit():
    view = ViewState((400, 200), (100, 100))
    before = view.visible()
    view.zoom_by(4, 10, 40)
    view.reset()
    assert view.visible() == before


def test_extreme_shapes_never_produce_an_empty_picture():
    _, _, size = ViewState((10000, 1), (100, 100)).visible()
    assert min(size) >= 1
