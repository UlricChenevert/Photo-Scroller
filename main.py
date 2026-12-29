"""Photo Scroller: show pictures from Nextcloud, as a random slideshow or one at a time."""
import argparse
import os
import sys
from functools import partial

from scripts.config.app_dir import get_app_dir
from scripts.config.load_config import load_config
from scripts.config.save_config import save_config
from scripts.config.template_dir import get_template_dir
from scripts.config.validate_config import validate_config
from scripts.display.load_image import load_image
from scripts.display.show_error import show_error
from scripts.display.show_picture import show_picture
from scripts.display.show_slideshow import show_slideshow
from scripts.errors import (
    AuthenticationError,
    ConfigError,
    PhotoScrollerError,
    PictureNotFoundError,
    RemoteNotFoundError,
)
from scripts.nextcloud.create_session import create_session
from scripts.nextcloud.download_file import download_file
from scripts.nextcloud.list_files import list_files
from scripts.pictures.filter_pictures import filter_pictures
from scripts.pictures.select_picture import select_picture
from scripts.setup.needs_setup import needs_setup
from scripts.setup.run_setup import run_setup
from scripts.version import VERSION

# Problems that different answers in setup can solve.
SETUP_ERRORS = (ConfigError, AuthenticationError, RemoteNotFoundError, PictureNotFoundError)


def pull_picture(config):
    """Download the configured picture and return its local path."""
    with create_session(config) as session:
        pictures = filter_pictures(list_files(session, config), config.extensions)
        picture = select_picture(pictures, config.picture_mode, config.picture_name)
        return download_file(session, config, picture.name)


def save_folders(app_dir, folders):
    """Remember the folders chosen in the slideshow."""
    folder = folders[0] if len(folders) == 1 else list(folders)
    save_config(app_dir, get_template_dir(), {"nextcloud": {"folder": folder}})


def main(argv=None, app_dir=None, env=os.environ):
    parser = argparse.ArgumentParser(prog="PhotoScroller", description=__doc__)
    parser.add_argument("--no-display", action="store_true", help="download one picture, open no window")
    parser.add_argument("--setup", action="store_true", help="ask for the settings again")
    parser.add_argument("--version", action="version", version=f"PhotoScroller {VERSION}")
    arguments = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")  # filenames the console cannot print

    try:
        app_dir = app_dir or get_app_dir()
        if arguments.setup or needs_setup(app_dir, env):
            use_window = not arguments.no_display
            if not run_setup(app_dir, get_template_dir(), env, use_window, arguments.setup):
                print("Setup was cancelled; nothing was changed", file=sys.stderr)
                return 1
        config = load_config(app_dir, env)
        validate_config(config)
        display = config.display_enabled and not arguments.no_display
        if display and config.picture_mode == "random":
            show_slideshow(config, partial(save_folders, app_dir))
            return 0
        path = pull_picture(config)
        image = load_image(path)
        print(f"Downloaded {path}", flush=True)
        if display:
            show_picture(image, path.name, config.max_width, config.max_height)
    except PhotoScrollerError as error:
        print(f"Error: {error}", file=sys.stderr)
        fixable = isinstance(error, SETUP_ERRORS)
        # A double-clicked exe's console closes at once, taking the message with it.
        if getattr(sys, "frozen", False) and not arguments.no_display:
            if show_error(str(error), offer_setup=fixable):
                return main(["--setup"], app_dir, env)
        elif fixable:
            print("Run again with --setup to change your settings", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
