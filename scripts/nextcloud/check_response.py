from scripts.errors import AuthenticationError, NextcloudError, RemoteNotFoundError


def check_response(response, what):
    """Raise a readable error unless the request for `what` succeeded."""
    status = response.status_code
    if 200 <= status < 300:
        return
    if 300 <= status < 400:
        target = response.headers.get("Location", "another address")
        raise NextcloudError(f"The server redirects to {target}. Update server_url to match")
    if status == 401:
        raise AuthenticationError("Nextcloud rejected the username or app password")
    if status == 403:
        raise NextcloudError(f"You are not allowed to open {what}")
    if status == 404:
        raise RemoteNotFoundError(f"Nextcloud could not find {what}. Check the photo folder")
    if status == 429:
        raise NextcloudError("Nextcloud got too many requests. Wait a few minutes and try again")
    if status == 503:
        raise NextcloudError("Nextcloud is unavailable, possibly in maintenance mode")
    raise NextcloudError(f"Nextcloud answered with error {status} for {what}")
