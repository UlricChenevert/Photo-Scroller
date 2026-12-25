from urllib.parse import urlsplit

from scripts.config.check_server_url import LOCAL_HOSTS
from scripts.errors import NextcloudError


def check_login_url(url, config):
    """Refuse sign-in addresses that are unencrypted or lead away from the chosen server."""
    try:
        parts = urlsplit(url) if isinstance(url, str) else None
        host = parts.hostname if parts else None
    except ValueError:
        host = None
    if not host or host != urlsplit(config.server_url).hostname:
        raise NextcloudError(
            f"{config.server_url} sends sign-ins to another address. "
            "Check the server address, or enter an app password instead"
        )
    if parts.scheme != "https" and not (parts.scheme == "http" and host in LOCAL_HOSTS):
        raise NextcloudError(
            f"{config.server_url} asks for an unencrypted sign-in, which is not safe. "
            "Enter an app password instead"
        )
