import ctypes
import sys
import tempfile
from pathlib import Path

from PIL import Image

from scripts.display.render_view import render_view
from scripts.display.view_state import ViewState
from scripts.errors import DisplayError

SPI_SETDESKWALLPAPER = 0x0014
SPI_GETDESKWALLPAPER = 0x0073
LONGEST_PATH = 1024


class DesktopBackground:
    """Shows pictures as the Windows desktop background, and puts the user's own one back.

    Windows is told not to save the change, so even after a crash or power cut the user's own
    background is back at the next sign-in.
    """

    def __init__(self):
        self._folder = None
        self._original = None
        self._shown = None

    @staticmethod
    def is_supported():
        return sys.platform == "win32"

    def show(self, image, screen_size):
        if self._folder is None:
            self._original = _get_wallpaper()
            self._folder = tempfile.TemporaryDirectory(
                prefix="photo-scroller-", ignore_cleanup_errors=True
            )
        rendered, offset = render_view(image, ViewState(image.size, screen_size))
        # The size of the screen, so that Windows' own fit, fill or tile setting changes nothing.
        background = Image.new("RGB", screen_size)
        background.paste(rendered, offset)
        # Two names in turn, because Windows ignores a new picture with the name of the old one.
        name = "b.bmp" if self._shown and self._shown.name == "a.bmp" else "a.bmp"
        path = Path(self._folder.name).resolve() / name
        try:
            background.save(path)
        except OSError as error:
            raise DisplayError(f"Could not save the desktop background: {error}") from None
        _set_wallpaper(str(path))
        self._shown = path

    def restore(self):
        """Bring the user's own background back. Does nothing if it was never replaced."""
        if self._folder is None:
            return
        # Not if the user has picked another background in the meantime.
        if self._shown and _get_wallpaper().casefold() == str(self._shown).casefold():
            try:
                _set_wallpaper(self._original)
            except DisplayError:
                pass  # Windows brings it back at the next sign-in
        self._folder.cleanup()
        self._folder = self._original = self._shown = None


def _get_wallpaper():
    path = ctypes.create_unicode_buffer(LONGEST_PATH)
    ctypes.windll.user32.SystemParametersInfoW(SPI_GETDESKWALLPAPER, LONGEST_PATH, path, 0)
    return path.value


def _set_wallpaper(path):
    if not ctypes.windll.user32.SystemParametersInfoW(SPI_SETDESKWALLPAPER, 0, path, 0):
        raise DisplayError("Windows did not allow changing the desktop background")
