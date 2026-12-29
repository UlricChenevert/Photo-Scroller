from scripts.errors import NextcloudError
from scripts.nextcloud.request_ocs import request_ocs


def get_user_id(session, config):
    """The name used in WebDAV addresses, which differs from the login name for email logins."""
    user_id = request_ocs(session, config, "cloud/user", "your account").get("id")
    if not isinstance(user_id, str) or not user_id:
        raise NextcloudError("The server did not answer like Nextcloud. Check the server address")
    return user_id
