import requests


def create_session(config):
    """HTTP session that signs in with the app password."""
    session = requests.Session()
    # Encoded here because requests would otherwise use Latin-1 and fail on other characters.
    session.auth = (config.username.encode("utf-8"), config.app_password.encode("utf-8"))
    return session
