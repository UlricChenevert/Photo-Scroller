from PIL import Image, ImageOps
from pillow_heif import register_heif_opener

from scripts.errors import ImageError

register_heif_opener()  # teaches Pillow to read HEIC pictures

UNREADABLE = (OSError, SyntaxError, ValueError, RuntimeError, Image.DecompressionBombError)


def load_image(path):
    """Open a picture at full size, turned upright."""
    try:
        with Image.open(path) as source:
            return ImageOps.exif_transpose(source).convert("RGB")
    except UNREADABLE as error:
        raise ImageError(f"{path.name} could not be opened as a picture: {error}") from None
