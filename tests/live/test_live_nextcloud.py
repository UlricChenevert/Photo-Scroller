"""Opt-in check against the real server set in config.toml (read-only on the server)."""
import os
from dataclasses import replace

import pytest

from scripts.config.app_dir import get_app_dir
from scripts.config.load_config import load_config
from scripts.config.validate_config import validate_config
from scripts.display.load_image import load_image
from scripts.nextcloud.create_session import create_session
from scripts.nextcloud.download_file import download_file
from scripts.nextcloud.list_files import list_files
from scripts.pictures.filter_pictures import filter_pictures
from scripts.pictures.select_picture import select_picture

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(
        os.environ.get("PHOTO_SCROLLER_LIVE") != "1", reason="set PHOTO_SCROLLER_LIVE=1 to run"
    ),
]


def test_pulls_a_real_picture(tmp_path):
    config = replace(load_config(get_app_dir(), os.environ), download_dir=tmp_path)
    validate_config(config)
    with create_session(config) as session:
        pictures = filter_pictures(list_files(session, config), config.extensions)
        picture = select_picture(pictures, config.picture_mode, config.picture_name)
        path = download_file(session, config, picture.name)
    assert load_image(path).width > 0
