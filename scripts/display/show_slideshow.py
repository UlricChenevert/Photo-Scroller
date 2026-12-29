import tkinter as tk

from scripts.display.enable_high_dpi import enable_high_dpi
from scripts.display.slideshow_window import SlideshowWindow
from scripts.errors import DisplayError
from scripts.nextcloud.create_session import create_session
from scripts.slideshow.slideshow_worker import SlideshowWorker


def show_slideshow(config, save_folders):
    """Show random pictures from the chosen folders until the window is closed.

    save_folders() is called with the folders whenever other ones are chosen.
    """
    with create_session(config) as session:
        worker = SlideshowWorker(session, config)
        # Before the window opens, so that a wrong setting is reported like any other error.
        worker.check()
        enable_high_dpi()
        try:
            viewer = SlideshowWindow(
                worker,
                config.max_width,
                config.max_height,
                config.seconds_per_picture,
                save_folders=save_folders,
            )
        except tk.TclError as error:
            raise DisplayError(f"Could not open a window: {error}") from None
        worker.start()
        try:
            viewer.window.mainloop()
        finally:
            viewer.background.restore()
            worker.stop()
