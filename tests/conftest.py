import io
import os
from datetime import datetime, timezone

import pytest
from PIL import Image
from pillow_heif import from_pillow

from tests.fake_nextcloud import FakeNextcloud


@pytest.fixture
def make_config(tmp_path):
    """Build a valid Config; keyword arguments replace single settings."""
    from scripts.config.config_model import Config

    def build(**changes):
        settings = {
            "server_url": "https://cloud.example.com",
            "username": "sam",
            "user_id": "sam",
            "app_password": "secret",
            "folder": "/Photos",
            "timeout_seconds": 5,
            "picture_mode": "first",
            "picture_name": "",
            "extensions": (".jpg", ".png"),
            "download_dir": tmp_path / "downloads",
            "display_enabled": True,
            "max_width": 800,
            "max_height": 600,
        }
        settings.update(changes)
        return Config(**settings)

    return build


@pytest.fixture
def make_image_bytes():
    """Encode a small real image."""

    def build(size=(40, 20), color="red", image_format="PNG", **save_options):
        buffer = io.BytesIO()
        image = Image.new("RGB", size, color)
        if image_format == "HEIF":
            # Not registered with Pillow here: that would hide the app forgetting to do it.
            heif = from_pillow(image)
            if "exif" in save_options:
                # Like an iPhone: rotation in both the EXIF data and the HEIC container.
                heif.info["exif"] = save_options.pop("exif").tobytes()
            heif.save(buffer, **save_options)
        else:
            image.save(buffer, image_format, **save_options)
        return buffer.getvalue()

    return build


@pytest.fixture
def start_fake_server(make_image_bytes):
    """Start fake Nextcloud servers that stop when the test ends."""
    running = []

    def start(**options):
        files = {
            "Photos/a.png": (make_image_bytes(color="red"), datetime(2026, 1, 1, tzinfo=timezone.utc)),
            "Photos/b #1 été.png": (
                make_image_bytes(color="blue"),
                datetime(2026, 1, 9, tzinfo=timezone.utc),
            ),
            "Photos/notes.txt": (b"hello", datetime(2026, 1, 20, tzinfo=timezone.utc)),
        }
        server = FakeNextcloud(files, **options)
        server.__enter__()
        running.append(server)
        return server

    yield start
    for server in running:
        server.__exit__()


@pytest.fixture
def fake_server(start_fake_server):
    return start_fake_server()


@pytest.fixture
def server_config(fake_server, make_config):
    """Like make_config, but pointing at the fake server."""
    return lambda **changes: make_config(**{"server_url": fake_server.url, **changes})


def pytest_terminal_summary(terminalreporter):
    """On GitHub, show the failed tests on the page of the run instead of only in its log."""
    failures = terminalreporter.getreports("failed") + terminalreporter.getreports("error")
    if not failures or os.environ.get("GITHUB_ACTIONS") != "true":
        return
    lines = []
    for report in failures[:30]:
        crash = getattr(report.longrepr, "reprcrash", None)
        reason = crash.message if crash else str(report.longrepr)[-600:]
        lines.append(f"{report.nodeid}: {reason[:600]}")
    text = f"{len(failures)} failed\n" + "\n".join(lines)
    text = text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    terminalreporter.write_line(f"::error title=Failed tests::{text}")
