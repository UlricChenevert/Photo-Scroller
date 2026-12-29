from scripts.errors import NextcloudError
from scripts.nextcloud.check_response import check_response
from scripts.nextcloud.network_errors import network_errors


def request_ocs(session, config, path, what):
    """Return the data that Nextcloud's own API gives at `path`."""
    with network_errors(config):
        response = session.get(
            f"{config.server_url}/ocs/v2.php/{path}?format=json",
            headers={"OCS-APIRequest": "true"},
            timeout=config.timeout_seconds,
            allow_redirects=False,
        )
    check_response(response, what)
    try:
        data = response.json()["ocs"]["data"]
    except (ValueError, KeyError, TypeError):
        data = None
    if not isinstance(data, dict):
        raise NextcloudError("The server did not answer like Nextcloud. Check the server address")
    return data
