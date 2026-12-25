from scripts.errors import NextcloudError
from scripts.nextcloud.check_response import check_response
from scripts.nextcloud.network_errors import network_errors


def get_user_id(session, config):
    """The name used in WebDAV addresses, which differs from the login name for email logins."""
    with network_errors(config):
        response = session.get(
            f"{config.server_url}/ocs/v2.php/cloud/user?format=json",
            headers={"OCS-APIRequest": "true"},
            timeout=config.timeout_seconds,
            allow_redirects=False,
        )
    check_response(response, "your account")
    try:
        user_id = response.json()["ocs"]["data"]["id"]
    except (ValueError, KeyError, TypeError):
        user_id = None
    if not isinstance(user_id, str) or not user_id:
        raise NextcloudError("The server did not answer like Nextcloud. Check the server address")
    return user_id
