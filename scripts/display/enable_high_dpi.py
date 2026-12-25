import ctypes
import sys


def enable_high_dpi():
    """Use real screen pixels on scaled Windows displays, so pictures are not blurred.

    Must run before the first window is created. Other systems need nothing.
    """
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass  # older Windows: the picture still shows, only less sharp
