from scripts.nextcloud.create_session import create_session
from scripts.nextcloud.list_folder import list_folder, parse_folders


def test_returns_files_and_direct_subfolders(fake_server, server_config):
    picture = fake_server.files["Photos/a.png"]
    fake_server.files["Photos/2026/x.png"] = picture
    fake_server.files["Photos/50% #1 été/06/y.png"] = picture
    with create_session(server_config()) as session:
        files, folders = list_folder(session, server_config())
        assert [file.name for file in files] == ["a.png", "b #1 été.png", "notes.txt"]
        assert folders == ["2026", "50% #1 été"]
        assert list_folder(session, server_config(folder="/"))[1] == ["Photos"]


def test_empty_listing():
    assert parse_folders(b'<d:multistatus xmlns:d="DAV:"/>') == []
