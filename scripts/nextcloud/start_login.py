from dataclasses import dataclass, field

import requests

from scripts.errors import NextcloudError, RemoteNotFoundError
from scripts.nextcloud.check_login_url import check_login_url
from scripts.nextcloud.check_response import check_response
from scripts.nextcloud.network_errors import network_errors

# Nextcloud shows this on the Grant access page and in the user's list of devices.
HEADERS = {"User-Agent": "Photo Scroller"}


@dataclass(frozen=True)
class Login:
    page_url: str
    poll_url: str
    token: str = field(repr=False)


def start_login(config):
    """Ask Nextcloud for a page where the user can grant access (Login Flow v2)."""
    with network_errors(config):
        response = requests.post(
            f"{config.server_url}/index.php/login/v2",
            headers=HEADERS,
            timeout=config.timeout_seconds,
            allow_redirects=False,
        )
    try:
        check_response(response, "the sign-in page")
        answer = response.json()
        login = Login(answer["login"], answer["poll"]["endpoint"], answer["poll"]["token"])
    except (RemoteNotFoundError, ValueError, KeyError, TypeError):
        raise NextcloudError(
            f"{config.server_url} does not look like Nextcloud. Check the server address, "
            "including the part after the first / if there is one"
        ) from None
    check_login_url(login.page_url, config)
    check_login_url(login.poll_url, config)
    return login
