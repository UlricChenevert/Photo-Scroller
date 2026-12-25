import re
from urllib.parse import urlsplit

from scripts.config.check_server_url import check_server_url

# Where Nextcloud's own pages start, for addresses copied from the browser.
PAGE = re.compile(r"/(index\.php|remote\.php|apps|login|settings)(/.*)?$")


def normalize_server_url(text):
    """Turn what the user typed or pasted into the server's address; ConfigError if unusable."""
    url = text.strip()
    if url and "://" not in url:
        url = f"https://{url}"
    check_server_url(url)
    parts = urlsplit(url)
    host = parts.netloc.rpartition("@")[2]  # leaves out a login typed into the address
    return f"{parts.scheme}://{host}{PAGE.sub('', parts.path)}".rstrip("/")
