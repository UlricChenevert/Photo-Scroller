from dataclasses import replace

from scripts.nextcloud.poll_login import poll_login
from scripts.nextcloud.start_login import start_login
from scripts.setup.open_browser import open_browser

POLL_INTERVAL = 2


def sign_in_with_browser(config, server_url, show_link, cancelled):
    """Open Nextcloud's Grant access page and wait; return (login name, app password) or None.

    `show_link` receives the page's address, for when no browser opens.
    """
    config = replace(config, server_url=server_url)
    login = start_login(config)
    if cancelled.is_set():
        return None
    show_link(login.page_url)
    open_browser(login.page_url)
    return poll_login(config, login, cancelled, POLL_INTERVAL)
