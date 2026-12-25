import pytest

from scripts.display.initial_window_size import initial_window_size

SCREEN = (2000, 1000)


@pytest.mark.parametrize(
    "image, maximum, expected",
    [
        ((800, 600), (1200, 800), (800, 600)),  # fits: shown at its own size
        ((4000, 2000), (1200, 800), (1200, 600)),  # limited by max_width
        ((2000, 4000), (1200, 800), (400, 800)),  # limited by max_height
        ((8000, 4000), (9999, 9999), (1700, 850)),  # limited by the screen
        ((40, 20), (1200, 800), (320, 240)),  # never too small to use
        ((40, 20), (100, 80), (100, 80)),  # but the configured limit still wins
    ],
)
def test_window_size(image, maximum, expected):
    assert initial_window_size(image, SCREEN, *maximum) == expected
