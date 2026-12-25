MAX_ZOOM = 8  # times the fitted size, or window pixels per picture pixel if that is more


class ViewState:
    """Which part of a picture is visible in a window, and how large.

    zoom 1 means the whole picture fits the window. The center is in picture pixels.
    """

    def __init__(self, image_size, window_size):
        self.image_size = image_size
        self.window_size = window_size
        self.reset()

    @property
    def fit_scale(self):
        return min(window / image for window, image in zip(self.window_size, self.image_size))

    @property
    def scale(self):
        """Window pixels per picture pixel."""
        return self.fit_scale * self.zoom

    def reset(self):
        self.zoom = 1
        self.center = tuple(side / 2 for side in self.image_size)

    def resize(self, width, height):
        self.window_size = (max(1, width), max(1, height))
        self._move_center(self.center)

    def zoom_by(self, factor, x=None, y=None):
        """Zoom in or out, keeping the picture point at window position (x, y) in place."""
        width, height = self.window_size
        from_middle = (0 if x is None else x - width / 2, 0 if y is None else y - height / 2)
        before = self.scale
        largest = max(MAX_ZOOM, MAX_ZOOM / self.fit_scale)
        self.zoom = min(largest, max(1, self.zoom * factor))
        after = self.scale
        self._move_center(
            middle + distance / before - distance / after
            for middle, distance in zip(self.center, from_middle)
        )

    def pan(self, dx, dy):
        """Move the picture by window pixels, as when dragging it."""
        self._move_center(
            middle - distance / self.scale for middle, distance in zip(self.center, (dx, dy))
        )

    def visible(self):
        """Return the visible picture area, its window position and its window size."""
        starts, ends, offsets, sizes = [], [], [], []
        for middle, image, window in zip(self.center, self.image_size, self.window_size):
            half = window / 2 / self.scale
            start, end = max(0, middle - half), min(image, middle + half)
            starts.append(start)
            ends.append(end)
            sizes.append(min(window, max(1, round((end - start) * self.scale))))
            offsets.append(round((start - middle) * self.scale + window / 2))
        return (*starts, *ends), tuple(offsets), tuple(sizes)

    def _move_center(self, center):
        """Set the center, kept where no empty space shows beside a picture that could fill it."""
        kept = []
        for wanted, image, window in zip(center, self.image_size, self.window_size):
            half = window / 2 / self.scale
            kept.append(image / 2 if image <= 2 * half else min(image - half, max(half, wanted)))
        self.center = tuple(kept)
