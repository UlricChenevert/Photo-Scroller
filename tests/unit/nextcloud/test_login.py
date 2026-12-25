"""Browser sign-in (Nextcloud's Login Flow v2) and the user ID lookup."""
import threading

import pytest

from scripts.errors import AuthenticationError, NextcloudError
from scripts.nextcloud import poll_login as poll_module
from scripts.nextcloud.create_session import create_session
from scripts.nextcloud.get_user_id import get_user_id
from scripts.nextcloud.poll_login import poll_login
from scripts.nextcloud.start_login import start_login


def poll(config, login, cancelled=None, **options):
    options = {"interval": 0.01, "lifetime": 5, **options}
    return poll_login(config, login, cancelled or threading.Event(), **options)


@pytest.mark.parametrize("subpath", ["", "/nextcloud"])
def test_granted_login_gives_name_and_password(start_fake_server, make_config, subpath):
    server = start_fake_server(subpath=subpath)
    config = make_config(server_url=server.url)
    login = start_login(config)
    assert login.page_url.startswith(server.url)
    assert "poll-token" not in repr(login)
    server.granted = True
    assert poll(config, login) == ("sam", "secret")
    # Nextcloud lists the new app password under this name.
    assert server.requests[0][2]["User-Agent"] == "Photo Scroller"


def test_waits_until_access_is_granted(fake_server, server_config):
    config = server_config()
    login = start_login(config)
    threading.Timer(0.2, lambda: setattr(fake_server, "granted", True)).start()
    assert poll(config, login) == ("sam", "secret")
    assert len(fake_server.requests) > 3


def test_cancelled(server_config):
    config = server_config()
    cancelled = threading.Event()
    cancelled.set()
    assert poll(config, start_login(config), cancelled) is None


def test_expired(server_config):
    config = server_config()
    with pytest.raises(NextcloudError, match="not granted in time"):
        poll(config, start_login(config), lifetime=0.05)


def test_short_network_failure_is_survived(fake_server, server_config, monkeypatch):
    config = server_config()
    login = start_login(config)
    fake_server.granted = True
    real, failures = poll_module.requests.post, [1, 2, 3]

    def flaky(*arguments, **options):
        if failures:
            failures.pop()
            raise poll_module.requests.ConnectionError("gone")
        return real(*arguments, **options)

    monkeypatch.setattr(poll_module.requests, "post", flaky)
    assert poll(config, login) == ("sam", "secret")


def test_lasting_network_failure_is_reported(server_config, monkeypatch):
    config = server_config()
    login = start_login(config)

    def fail(*_, **__):
        raise poll_module.requests.ConnectionError("gone")

    monkeypatch.setattr(poll_module.requests, "post", fail)
    with pytest.raises(NextcloudError, match="Could not connect"):
        poll(config, login)


@pytest.mark.parametrize("which", ["login_url", "poll_url"])
@pytest.mark.parametrize("url", ["https://evil.example.com/x", "file:///c:/x", "javascript:x", "", 7])
def test_addresses_elsewhere_are_refused(fake_server, server_config, which, url):
    setattr(fake_server, which, url or "x")
    with pytest.raises(NextcloudError, match="another address"):
        start_login(server_config())


def test_unencrypted_address_is_refused(monkeypatch, make_config):
    from scripts.nextcloud.check_login_url import check_login_url

    config = make_config()
    check_login_url("https://cloud.example.com/login", config)
    with pytest.raises(NextcloudError, match="unencrypted"):
        check_login_url("http://cloud.example.com/login", config)


def test_redirect_is_not_followed(fake_server, start_fake_server, server_config):
    other = start_fake_server()
    fake_server.redirect_to = other.url
    with pytest.raises(NextcloudError, match="redirects"):
        start_login(server_config())
    assert other.requests == []


def test_server_that_is_not_nextcloud(fake_server, server_config):
    with pytest.raises(NextcloudError, match="does not look like Nextcloud"):
        start_login(server_config(server_url=fake_server.url + "/wrong"))


def test_user_id_of_someone_signing_in_by_email(start_fake_server, make_config):
    server = start_fake_server(username="sam@example.com", user_id="sam-42")
    config = make_config(server_url=server.url, username="sam@example.com")
    with create_session(config) as session:
        assert get_user_id(session, config) == "sam-42"


def test_user_id_needs_the_right_password(server_config):
    config = server_config(app_password="wrong")
    with create_session(config) as session, pytest.raises(AuthenticationError):
        get_user_id(session, config)


def test_user_id_from_something_else(fake_server, server_config):
    config = server_config(server_url=fake_server.url + "/wrong")
    with create_session(config) as session, pytest.raises(NextcloudError):
        get_user_id(session, config)
