import random

import pytest

from scripts.pictures.picture_pool import PicturePool, is_inside


@pytest.fixture
def pool():
    """/Photos with one picture, /Photos/2026 with two and /Photos/2026b with one."""
    pool = PicturePool("Photos/", random.Random(1))
    pool.add_scanned("/Photos", ["base.jpg"], ["2026b", "2026"])
    pool.add_scanned("/Photos/2026", ["x.jpg", "y.jpg"], [])
    pool.add_scanned("/Photos/2026b", ["z.jpg"], [])
    return pool


def show(pool):
    picture = pool.choose()
    pool.add_shown(picture)
    return picture.path


@pytest.mark.parametrize(
    "folder, parent, expected",
    [
        ("/Photos", "/Photos", True),
        ("/Photos/2026/06", "/Photos", True),
        ("/Photos2", "/Photos", False),
        ("/Photos", "/", True),
        ("/", "/", True),
    ],
)
def test_is_inside(folder, parent, expected):
    assert is_inside(folder, parent) is expected


def test_starts_at_the_base_folder_and_lists_folders_in_order(pool):
    assert pool.selected == "/Photos"
    assert pool.folders == ["/Photos", "/Photos/2026", "/Photos/2026b"]
    assert PicturePool("").base == "/"


def test_shows_every_picture_once_before_repeating(pool):
    everything = {
        "/Photos/base.jpg", "/Photos/2026/x.jpg", "/Photos/2026/y.jpg", "/Photos/2026b/z.jpg",
    }
    shown = [show(pool) for _ in range(8)]
    assert set(shown[:4]) == set(shown[4:]) == everything
    assert shown[3] != shown[4]


def test_selected_folder_limits_the_pictures(pool):
    pool.select("/Photos/2026")
    assert {show(pool) for _ in range(6)} == {"/Photos/2026/x.jpg", "/Photos/2026/y.jpg"}


def test_no_repeats_while_the_selected_folder_is_still_searched():
    pool = PicturePool("/Photos")
    pool.add_scanned("/Photos", ["only.jpg"], ["2026"])
    assert show(pool) == "/Photos/only.jpg"
    assert pool.choose() is None
    pool.add_scanned("/Photos/2026", [], [])
    assert show(pool) == "/Photos/only.jpg"


def test_searches_the_selected_folder_first():
    pool = PicturePool("/")
    pool.add_scanned("/", [], ["a", "b", "c"])
    pool.select("/b")
    assert pool.next_to_scan() == "/b"
    pool.add_scanned("/b", [], [])
    assert pool.next_to_scan() in ("/a", "/c")
    assert not pool.searching_selected()


def test_history_survives_removing_a_picture(pool):
    pool.select("/Photos/2026")
    first, second = show(pool), show(pool)
    assert pool.neighbor(-1).path == first
    pool.remove(pool.neighbor(-1))
    assert pool.neighbor(0).path == second
    assert pool.neighbor(-1) is None
    assert {show(pool) for _ in range(3)} == {second}
