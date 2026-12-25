import tkinter as tk

from scripts.display.enable_high_dpi import enable_high_dpi
from scripts.display.picture_window import PictureWindow
from scripts.errors import DisplayError


def show_picture(image, title, max_width, max_height):
    """Show the picture in a window and wait until it is closed (Esc or the X button)."""
    enable_high_dpi()
    try:
        viewer = PictureWindow(image, title, max_width, max_height)
    except tk.TclError as error:
        raise DisplayError(f"Could not open a window: {error}") from None
    viewer.window.mainloop()
