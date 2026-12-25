import pytest

from scripts.errors import AuthenticationError, NextcloudError, RemoteNotFoundError
from scripts.nextcloud.create_session import create_session
from scripts.nextcloud.list_files import list_files


def names(config):
    with create_session(config) as session:
        return [f.name for f in list_files(session, config)]


def test_lists_files_in_folder_only(fake_server, server_config):
    fake_server.files["Photos/deeper/hidden.png"] = fake_server.files["Photos/a.png"]
    assert names(server_config()) == ["a.png", "b #1 été.png", "notes.txt"]
    method, _, headers = fake_server.requests[0]
    assert (method, headers["Depth"]) == ("PROPFIND", "1")


def test_wrong_password(fake_server, server_config):
    with pytest.raises(AuthenticationError):
        names(server_config(app_password="wrong"))


def test_missing_folder_is_named(fake_server, server_config):
    with pytest.raises(RemoteNotFoundError, match="/Nope"):
        names(server_config(folder="/Nope"))


def test_non_ascii_credentials(start_fake_server, make_config):
    server = start_fake_server(username="zoë", password="pässword€")
    config = make_config(
        server_url=server.url, username="zoë", user_id="zoë", app_password="pässword€"
    )
    assert "a.png" in names(config)


def test_redirect_is_not_followed(fake_server, start_fake_server, server_config):
    other = start_fake_server()
    fake_server.redirect_to = other.url
    with pytest.raises(NextcloudError, match="server_url"):
        names(server_config())
    assert other.requests == []


def test_timeout(fake_server, server_config):
    fake_server.delay_seconds = 5
    with pytest.raises(NextcloudError, match="did not answer"):
        names(server_config(timeout_seconds=0.2))


def test_server_not_running(make_config):
    with pytest.raises(NextcloudError, match="Could not connect"):
        names(make_config(server_url="http://127.0.0.1:1", timeout_seconds=1))
