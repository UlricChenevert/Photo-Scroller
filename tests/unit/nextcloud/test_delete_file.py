import pytest

from scripts.errors import NextcloudError
from scripts.nextcloud.create_session import create_session
from scripts.nextcloud.delete_file import delete_file
from scripts.nextcloud.has_trash import has_trash


@pytest.fixture
def config(server_config):
    return server_config()


@pytest.fixture
def session(config):
    with create_session(config) as session:
        yield session


def test_deletes_just_that_file(session, config, fake_server):
    delete_file(session, config, "b #1 été.png")
    assert fake_server.trash == ["Photos/b #1 été.png"]
    assert "Photos/a.png" in fake_server.files


def test_already_gone_is_fine(session, config):
    delete_file(session, config, "gone.png")


@pytest.mark.parametrize("name", ["", ".", ".."])
def test_never_deletes_a_folder(session, config, fake_server, name):
    with pytest.raises(ValueError):
        delete_file(session, config, name)
    assert fake_server.requests == []


@pytest.mark.parametrize("status, message", [(403, "not allowed"), (423, "locked"), (500, "500")])
def test_refusals_are_explained(session, config, fake_server, status, message):
    fake_server.refuse_deletes = status
    with pytest.raises(NextcloudError, match=message):
        delete_file(session, config, "a.png")


@pytest.mark.parametrize("available", [True, False])
def test_has_trash(session, config, fake_server, available):
    fake_server.has_trash = available
    assert has_trash(session, config) is available
