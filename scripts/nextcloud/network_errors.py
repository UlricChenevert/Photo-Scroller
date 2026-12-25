from contextlib import contextmanager

import requests
from urllib3.exceptions import ReadTimeoutError

from scripts.errors import NextcloudError


@contextmanager
def network_errors(config):
    """Turn connection problems inside the block into readable errors."""
    try:
        yield
    except requests.RequestException as error:
        raise NextcloudError(_describe(error, config)) from None


def _describe(error, config):
    server = config.server_url
    # requests reports a stall halfway through a download as a plain ConnectionError.
    stalled = bool(error.args) and isinstance(error.args[0], ReadTimeoutError)
    if stalled or isinstance(error, requests.ReadTimeout):
        return f"{server} did not answer within {config.timeout_seconds} s"
    if isinstance(error, requests.exceptions.SSLError):
        return f"A secure connection to {server} failed: {error}"
    if isinstance(error, requests.exceptions.ChunkedEncodingError):
        return f"The connection to {server} was interrupted"
    if isinstance(error, requests.ConnectionError):
        return f"Could not connect to {server}. Check server_url and your internet connection"
    return f"Request to {server} failed: {error}"
