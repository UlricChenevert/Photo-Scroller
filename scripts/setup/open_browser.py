import os
import sys
import webbrowser


def open_browser(url):
    """Open the page in the user's browser, if there is a desktop to show it on."""
    if sys.platform not in ("win32", "darwin"):
        if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
            return  # would start a text browser on top of setup's questions
        if getattr(sys, "frozen", False):
            _open_with_system_libraries(url)
            return
    webbrowser.open(url)


def _open_with_system_libraries(url):
    """The built program points Linux at its own libraries, which would break the browser."""
    bundled = os.environ.pop("LD_LIBRARY_PATH", None)
    original = os.environ.get("LD_LIBRARY_PATH_ORIG")  # saved by PyInstaller
    if original:
        os.environ["LD_LIBRARY_PATH"] = original
    try:
        webbrowser.open(url)
    finally:
        os.environ.pop("LD_LIBRARY_PATH", None)
        if bundled is not None:
            os.environ["LD_LIBRARY_PATH"] = bundled
