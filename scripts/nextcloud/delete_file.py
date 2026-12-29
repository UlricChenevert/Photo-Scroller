from scripts.errors import NextcloudError, RemoteNotFoundError
from scripts.nextcloud.build_dav_url import build_dav_url
from scripts.nextcloud.check_response import check_response
from scripts.nextcloud.network_errors import network_errors

REFUSALS = {403: "You are not allowed to delete it", 423: "It is locked by someone else"}


def delete_file(session, config, filename):
    """Delete one file from the configured folder. Nextcloud moves it to the trash if it has one."""
    if filename in ("", ".", ".."):
        raise ValueError("a file name is needed")  # the address would be that of the whole folder
    with network_errors(config):
        response = session.delete(
            build_dav_url(config, filename), timeout=config.timeout_seconds, allow_redirects=False
        )
    if response.status_code in REFUSALS:
        raise NextcloudError(REFUSALS[response.status_code])
    try:
        check_response(response, f"file '{filename}'")
    except RemoteNotFoundError:
        pass  # somebody else already deleted it
