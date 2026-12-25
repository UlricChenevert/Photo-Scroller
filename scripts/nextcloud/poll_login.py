import time

import requests

from scripts.errors import NextcloudError
from scripts.nextcloud.check_response import check_response
from scripts.nextcloud.network_errors import network_errors
from scripts.nextcloud.start_login import HEADERS

FAILURES_ALLOWED = 4  # in a row, so that a short network problem does not end the sign-in


def poll_login(config, login, cancelled, interval=2, lifetime=20 * 60):
    """Wait until access is granted; return (login name, app password), or None if cancelled."""
    deadline = time.monotonic() + lifetime
    failures = 0
    while not cancelled.wait(interval):
        if time.monotonic() > deadline:
            raise NextcloudError("Access was not granted in time. Sign in again")
        try:
            answer = _ask(config, login)
        except NextcloudError:
            failures += 1
            if failures > FAILURES_ALLOWED:
                raise
            continue
        failures = 0
        if answer:
            return answer
    return None


def _ask(config, login):
    with network_errors(config):
        response = requests.post(
            login.poll_url,
            data={"token": login.token},
            headers=HEADERS,
            timeout=config.timeout_seconds,
            allow_redirects=False,
        )
    if response.status_code == 404:
        return None  # not granted yet
    check_response(response, "the sign-in")
    try:
        answer = response.json()
        return answer["loginName"], answer["appPassword"]
    except (ValueError, KeyError, TypeError):
        raise NextcloudError("Nextcloud gave an unusable answer to the sign-in") from None
