from dataclasses import replace

import pytest

from scripts.config.validate_config import validate_config
from scripts.errors import ConfigError


def test_accepts_valid_config(make_config):
    validate_config(make_config())


@pytest.mark.parametrize("url", ["http://localhost:8080", "http://127.0.0.1:9/nextcloud"])
def test_allows_plain_http_for_this_computer_only(make_config, url):
    validate_config(make_config(server_url=url))


@pytest.mark.parametrize(
    "changes, message",
    [
        ({"server_url": ""}, "server_url"),
        ({"server_url": "cloud.example.com"}, "server_url"),
        ({"server_url": "http://cloud.example.com"}, "https"),
        ({"server_url": "http://localhost.evil.com"}, "https"),
        ({"server_url": "https://YOUR-SERVER"}, "server_url"),
        ({"server_url": "https://[bad"}, "server_url"),
        ({"server_url": 5}, "server_url"),
        ({"username": ""}, "username"),
        ({"username": "YOUR-USERNAME"}, "username"),
        ({"app_password": ""}, "app password"),
        ({"folder": 3}, "folder"),
        ({"folder": None}, "folder"),
        ({"more_folders": (3,)}, "folder"),
        ({"more_folders": ("/a/../b",)}, "folder"),
        ({"folder": "/Photos/../other"}, "folder"),
        ({"timeout_seconds": 0}, "timeout_seconds"),
        ({"timeout_seconds": "ten"}, "timeout_seconds"),
        ({"timeout_seconds": True}, "timeout_seconds"),
        ({"picture_mode": "best"}, "mode"),
        ({"picture_mode": "name", "picture_name": ""}, "name"),
        ({"extensions": ()}, "extensions"),
        ({"max_width": 0}, "max_width"),
        ({"max_height": -1}, "max_height"),
        ({"display_enabled": "no"}, "enabled"),
        ({"seconds_per_picture": 0}, "seconds_per_picture"),
        ({"seconds_per_picture": "fast"}, "seconds_per_picture"),
        ({"seconds_per_picture": float("inf")}, "seconds_per_picture"),
    ],
)
def test_rejects_bad_setting_with_its_name(make_config, changes, message):
    with pytest.raises(ConfigError, match=message):
        validate_config(replace(make_config(), **changes))
