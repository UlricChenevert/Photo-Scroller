SMALLEST = (320, 240)
SCREEN_SHARE = 0.85  # leaves room for the title bar and taskbar


def initial_window_size(image_size, screen_size, max_width, max_height):
    """Window size with the picture's shape, within the screen and the configured maximum."""
    limits = [
        min(maximum, int(screen * SCREEN_SHARE))
        for maximum, screen in zip((max_width, max_height), screen_size)
    ]
    scale = min(1, *(limit / side for limit, side in zip(limits, image_size)))
    width, height = (
        min(limit, max(smallest, round(side * scale)))
        for limit, smallest, side in zip(limits, SMALLEST, image_size)
    )
    return width, height
