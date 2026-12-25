from PIL import Image


def render_view(image, view):
    """Scale just the visible part of the picture; return it with its window position."""
    box, offset, size = view.visible()
    # reducing_gap shrinks large photos in two steps, which is much faster and looks the same.
    return image.resize(size, Image.Resampling.BICUBIC, box=box, reducing_gap=2.0), offset
