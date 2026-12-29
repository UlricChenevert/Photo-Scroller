"""Runs the real background thread against the fake server."""
import queue

import pytest

from scripts.errors import RemoteNotFoundError
from scripts.nextcloud.create_session import create_session
from scripts.slideshow.slideshow_worker import SlideshowWorker


@pytest.fixture
def start(fake_server, server_config):
    fake_server.files["Photos/2026/06/x.png"] = fake_server.files["Photos/a.png"]
    fake_server.files["Photos/2026/y.png"] = fake_server.files["Photos/a.png"]
    workers = []

    def build(**changes):
        config = server_config(**changes)
        worker = SlideshowWorker(create_session(config), config, retry_seconds=0.05)
        workers.append(worker)
        worker.start()
        return worker

    yield build
    for worker in workers:
        worker.stop()
        assert not worker._thread.is_alive()


def wait_for(worker, kind):
    while True:
        event = worker.events.get(timeout=5)
        if event.kind == kind:
            return event


def test_goes_through_all_subfolders(start):
    worker = start()
    shown = set()
    for _ in range(4):
        event = wait_for(worker, "picture")
        assert event.image.size == (40, 20)
        shown.add(event.value)
        worker.next()
    assert shown == {
        "/Photos/a.png", "/Photos/b #1 été.png", "/Photos/2026/y.png", "/Photos/2026/06/x.png",
    }


def test_selecting_a_folder(start):
    worker = start()
    wait_for(worker, "picture")
    worker.select(["/Photos/2026/06"])
    event = wait_for(worker, "picture")
    while event.selected == ("/Photos",):
        event = wait_for(worker, "picture")
    assert (event.selected, event.value) == (("/Photos/2026/06",), "/Photos/2026/06/x.png")


def test_previous_and_next_retrace_the_history(start):
    worker = start()
    first = wait_for(worker, "picture").value
    worker.next()
    second = wait_for(worker, "picture").value
    worker.previous()
    assert wait_for(worker, "picture").value == first
    worker.next()
    assert wait_for(worker, "picture").value == second


def test_previous_at_the_start_does_nothing(start):
    worker = start()
    wait_for(worker, "picture")
    worker.previous()
    with pytest.raises(queue.Empty):
        while worker.events.get(timeout=0.5).kind != "picture":
            pass


def test_unreadable_pictures_are_skipped(start, fake_server):
    for name in ("Photos/a.png", "Photos/b #1 été.png", "Photos/2026/y.png"):
        fake_server.files[name] = (b"garbage", fake_server.files[name][1])
    worker = start()
    for _ in range(3):
        assert wait_for(worker, "picture").value == "/Photos/2026/06/x.png"
        worker.next()


def test_folder_without_pictures(start, fake_server):
    fake_server.files["Empty/notes.txt"] = fake_server.files["Photos/notes.txt"]
    assert wait_for(start(folder="/Empty"), "empty").selected == ("/Empty",)


def test_recovers_when_the_connection_returns(start, fake_server):
    fake_server.truncate_downloads = True
    worker = start()
    assert "Trying again" in wait_for(worker, "error").value
    fake_server.truncate_downloads = False
    assert wait_for(worker, "picture").image


def test_wrong_password_is_not_retried(start, fake_server):
    worker = start(app_password="wrong")
    assert "app password" in wait_for(worker, "error").value
    worker._thread.join(timeout=5)
    assert len(fake_server.requests) == 1


def test_leaves_no_downloads_behind(start, tmp_path):
    worker = start()
    wait_for(worker, "picture")
    folder = worker._config.download_dir
    worker.stop()
    assert not folder.exists()
    assert not (tmp_path / "downloads").exists()


def test_plays_from_several_folders(start, fake_server):
    fake_server.files["Shared/s.png"] = fake_server.files["Photos/a.png"]
    worker = start(folder="/Photos/2026", more_folders=("/Shared", "/Gone"))
    shown = set()
    for _ in range(3):
        shown.add(wait_for(worker, "picture").value)
        worker.next()
    assert shown == {"/Photos/2026/y.png", "/Photos/2026/06/x.png", "/Shared/s.png"}


def test_check_accepts_a_missing_folder_beside_a_good_one(server_config):
    def check(**changes):
        config = server_config(**changes)
        SlideshowWorker(create_session(config), config).check()

    check(folder="/Gone", more_folders=("/Photos",))
    with pytest.raises(RemoteNotFoundError, match="/Gone"):
        check(folder="/Gone", more_folders=("/Gone too",))


def test_lists_subfolders_for_the_folder_picker(start):
    worker = start()
    worker.list_subfolders("/")
    assert wait_for(worker, "subfolders").value == ("/", ["/Photos"])
    worker.list_subfolders("/Photos")
    assert wait_for(worker, "subfolders").value == ("/Photos", ["/Photos/2026"])
    worker.list_subfolders("/Nope")
    assert wait_for(worker, "subfolders").value == ("/Nope", None)


def test_deleting_moves_on_and_never_shows_the_picture_again(start, fake_server):
    worker = start()
    deleted = wait_for(worker, "picture").value
    worker.delete(deleted)
    assert wait_for(worker, "deleted").value == deleted
    assert fake_server.trash == [deleted.lstrip("/")]
    shown = set()
    for _ in range(6):
        shown.add(wait_for(worker, "picture").value)
        worker.next()
    assert len(shown) == 3 and deleted not in shown


def test_deleting_the_last_picture(start):
    worker = start(folder="/Photos/2026/06")
    worker.delete(wait_for(worker, "picture").value)
    assert wait_for(worker, "empty")


def test_nothing_is_deleted_without_a_trash(start, fake_server):
    fake_server.has_trash = False
    worker = start()
    worker.delete(wait_for(worker, "picture").value)
    assert "no trash" in wait_for(worker, "delete_failed").value
    assert "DELETE" not in [request[0] for request in fake_server.requests]


def test_a_refused_delete_is_reported_and_not_repeated(start, fake_server):
    fake_server.refuse_deletes = 403
    worker = start()
    path = wait_for(worker, "picture").value
    worker.delete(path)
    message = wait_for(worker, "delete_failed").value
    assert path.rsplit("/")[-1] in message and "not allowed" in message
    worker.next()
    wait_for(worker, "picture")
    assert [request[0] for request in fake_server.requests].count("DELETE") == 1


def test_a_confirmed_delete_still_happens_when_the_window_closes(start, fake_server):
    worker = start()
    path = wait_for(worker, "picture").value
    worker.delete(path)
    worker.stop()
    assert fake_server.trash == [path.lstrip("/")]
