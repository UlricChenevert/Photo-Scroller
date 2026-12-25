import pytest

from scripts.errors import NextcloudError, PhotoScrollerError, RemoteNotFoundError
from scripts.nextcloud.create_session import create_session
from scripts.nextcloud.download_file import download_file


def fetch(config, name):
    with create_session(config) as session:
        return download_file(session, config, name)


@pytest.mark.parametrize("name", ["a.png", "b #1 été.png"])
def test_saves_identical_bytes(fake_server, server_config, name):
    config = server_config()
    path = fetch(config, name)
    assert path == config.download_dir / name
    assert path.read_bytes() == fake_server.files[f"Photos/{name}"][0]
    assert list(config.download_dir.iterdir()) == [path]


def test_replaces_an_older_copy(fake_server, server_config):
    config = server_config()
    config.download_dir.mkdir()
    (config.download_dir / "a.png").write_bytes(b"old")
    assert fetch(config, "a.png").read_bytes() == fake_server.files["Photos/a.png"][0]


def test_hostile_name_stays_in_download_folder(fake_server, server_config):
    config = server_config()
    fake_server.files["Photos/..\\..\\evil.png"] = fake_server.files["Photos/a.png"]
    path = fetch(config, "..\\..\\evil.png")
    assert path.resolve().parent == config.download_dir.resolve()


def test_missing_file(fake_server, server_config):
    config = server_config()
    with pytest.raises(RemoteNotFoundError, match="gone.png"):
        fetch(config, "gone.png")


def test_interrupted_download_keeps_old_copy_and_leaves_no_partial(fake_server, server_config):
    config = server_config()
    config.download_dir.mkdir()
    old = config.download_dir / "a.png"
    old.write_bytes(b"old")
    fake_server.truncate_downloads = True
    with pytest.raises(NextcloudError):
        fetch(config, "a.png")
    assert old.read_bytes() == b"old"
    assert list(config.download_dir.iterdir()) == [old]


def test_stalled_download(fake_server, server_config):
    config = server_config(timeout_seconds=0.3)
    fake_server.stall_downloads = True
    with pytest.raises(NextcloudError, match="did not answer"):
        fetch(config, "a.png")
    assert list(config.download_dir.iterdir()) == []


def test_unwritable_download_folder(fake_server, server_config, tmp_path):
    blocker = tmp_path / "file"
    blocker.write_text("not a folder")
    with pytest.raises(PhotoScrollerError, match="Could not save"):
        fetch(server_config(download_dir=blocker), "a.png")
