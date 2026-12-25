import random
from datetime import datetime, timezone

from scripts.errors import PictureNotFoundError

MODES = ("first", "newest", "random", "name")
OLDEST = datetime.min.replace(tzinfo=timezone.utc)


def select_picture(pictures, mode, name="", rng=random):
    """Pick one picture according to the configured mode."""
    if mode not in MODES:
        raise ValueError(f"Unknown mode: {mode}")
    if not pictures:
        raise PictureNotFoundError("No pictures of the configured types were found in the folder")
    if mode == "first":
        return min(pictures, key=lambda picture: picture.name.casefold())
    if mode == "newest":
        return max(pictures, key=lambda picture: picture.modified or OLDEST)
    if mode == "random":
        return rng.choice(pictures)
    for picture in pictures:
        if picture.name == name:
            return picture
    raise PictureNotFoundError(f"There is no picture named '{name}' in the folder")
