from urllib.parse import urlsplit

from scripts.errors import ConfigError

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


def check_server_url(url):
    """Raise ConfigError unless the address is complete and keeps the password encrypted."""
    try:
        parts = urlsplit(url) if isinstance(url, str) else None
        host = parts.hostname if parts else None
    except ValueError:
        host = None
    if not host or parts.scheme not in ("http", "https") or host == "your-server":
        raise ConfigError(
            "server_url must be your Nextcloud address, such as https://cloud.example.com"
        )
    if parts.scheme != "https" and host not in LOCAL_HOSTS:
        raise ConfigError(
            "server_url must start with https:// so your password is not sent unencrypted"
        )
