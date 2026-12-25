"""Runs the real background thread against the fake server."""
import queue

import pytest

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
    assert worker.pool.folders == ["/Photos", "/Photos/2026", "/Photos/2026/06"]


def test_selecting_a_folder(start):
    worker = start()
    while "/Photos/2026/06" not in wait_for(worker, "folders").value:
        pass  # the window only offers folders that were found
    worker.select("/Photos/2026/06")
    event = wait_for(worker, "picture")
    assert (event.selected, event.value) == ("/Photos/2026/06", "/Photos/2026/06/x.png")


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
    assert wait_for(start(folder="/Empty"), "empty").selected == "/Empty"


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
