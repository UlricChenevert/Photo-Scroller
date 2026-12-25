from PIL import Image, ImageDraw, ImageOps

GRID = 24  # the shapes below are drawn on a 24 x 24 grid
OVERSAMPLING = 8  # drawn larger, then shrunk, for smooth edges

ICONS = {
    "previous": [],  # "next", mirrored
    "next": [("bar", (16, 5, 18, 19)), ("shape", [(6, 5), (6, 19), (15, 12)])],
    "play": [("shape", [(8, 4), (8, 20), (20, 12)])],
    "pause": [("bar", (6, 5, 10, 19)), ("bar", (14, 5, 18, 19))],
    "fullscreen": [
        ("line", [(4, 9), (4, 4), (9, 4)]),
        ("line", [(15, 4), (20, 4), (20, 9)]),
        ("line", [(20, 15), (20, 20), (15, 20)]),
        ("line", [(9, 20), (4, 20), (4, 15)]),
    ],
    "exit_fullscreen": [
        ("line", [(9, 4), (9, 9), (4, 9)]),
        ("line", [(15, 4), (15, 9), (20, 9)]),
        ("line", [(20, 15), (15, 15), (15, 20)]),
        ("line", [(4, 15), (9, 15), (9, 20)]),
    ],
}


def draw_icon(name, size, color):
    """Draw a control icon. Drawn here because icon fonts differ between systems."""
    if name == "previous":
        return ImageOps.mirror(draw_icon("next", size, color))
    scale = size * OVERSAMPLING / GRID
    mask = Image.new("L", (size * OVERSAMPLING,) * 2)
    draw = ImageDraw.Draw(mask)
    for kind, points in ICONS[name]:
        if kind == "bar":
            draw.rectangle([value * scale for value in points], fill=255)
            continue
        points = [(x * scale, y * scale) for x, y in points]
        if kind == "shape":
            draw.polygon(points, fill=255)
        else:
            draw.line(points, fill=255, width=round(2 * scale), joint="curve")
    icon = Image.new("RGBA", (size, size), color)
    icon.putalpha(mask.resize((size, size), Image.Resampling.BOX))
    return icon
