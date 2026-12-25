import os
import tempfile
from pathlib import Path

import requests

from scripts.errors import PhotoScrollerError
from scripts.nextcloud.build_dav_url import build_dav_url
from scripts.nextcloud.check_response import check_response
from scripts.nextcloud.network_errors import network_errors
from scripts.nextcloud.safe_filename import safe_filename

CHUNK_BYTES = 256 * 1024


def download_file(session, config, filename):
    """Download one file from the configured folder and return its local path."""
    target = config.download_dir / safe_filename(filename)
    with network_errors(config):
        with session.get(
            build_dav_url(config, filename),
            stream=True,
            timeout=config.timeout_seconds,
            allow_redirects=False,
        ) as response:
            check_response(response, f"file '{filename}'")
            try:
                _save(response, target)
            except requests.RequestException:
                raise  # also an OSError, but a network problem rather than a disk one
            except OSError as error:
                raise PhotoScrollerError(f"Could not save {target}: {error}") from None
    return target


def _save(response, target):
    """Write to a temporary file first, so a failure never leaves half a picture."""
    target.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=target.parent, suffix=".part")
    try:
        with os.fdopen(handle, "wb") as file:
            for chunk in response.iter_content(CHUNK_BYTES):
                file.write(chunk)
        os.replace(temporary, target)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise
