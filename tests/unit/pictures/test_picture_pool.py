import random

import pytest

from scripts.pictures.folder_paths import is_inside
from scripts.pictures.picture_pool import Picture, PicturePool


@pytest.fixture
def pool():
    """/Photos with one picture, /Photos/2026 with two and /Photos/2026b with one."""
    pool = PicturePool(["Photos/"], random.Random(1))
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


def test_starts_with_the_given_folders(pool):
    assert pool.selected == ("/Photos",)
    assert PicturePool([""]).selected == ("/",)


def test_shows_every_picture_once_before_repeating(pool):
    everything = {
        "/Photos/base.jpg", "/Photos/2026/x.jpg", "/Photos/2026/y.jpg", "/Photos/2026b/z.jpg",
    }
    shown = [show(pool) for _ in range(8)]
    assert set(shown[:4]) == set(shown[4:]) == everything
    assert shown[3] != shown[4]


def test_selected_folder_limits_the_pictures(pool):
    pool.select(["/Photos/2026"])
    assert {show(pool) for _ in range(6)} == {"/Photos/2026/x.jpg", "/Photos/2026/y.jpg"}


def test_no_repeats_while_the_selected_folder_is_still_searched():
    pool = PicturePool(["/Photos"])
    pool.add_scanned("/Photos", ["only.jpg"], ["2026"])
    assert show(pool) == "/Photos/only.jpg"
    assert pool.choose() is None
    pool.add_scanned("/Photos/2026", [], [])
    assert show(pool) == "/Photos/only.jpg"


def test_searches_the_selected_folder_first():
    pool = PicturePool(["/"])
    pool.add_scanned("/", [], ["a", "b", "c"])
    pool.select(["/b"])
    assert pool.next_to_scan() == "/b"
    pool.add_scanned("/b", [], [])
    assert pool.next_to_scan() is None  # the others are not needed
    assert not pool.searching_selected()


def test_history_survives_removing_a_picture(pool):
    pool.select(["/Photos/2026"])
    first, second = show(pool), show(pool)
    assert pool.neighbor(-1).path == first
    pool.remove(pool.neighbor(-1))
    assert pool.neighbor(0).path == second
    assert pool.neighbor(-1) is None
    assert {show(pool) for _ in range(3)} == {second}


def test_plays_from_several_folders(pool):
    pool.select(["/Photos/2026b", "/Shared"])
    assert pool.next_to_scan() == "/Shared"
    pool.add_scanned("/Shared", ["s.jpg"], [])
    assert {show(pool) for _ in range(6)} == {"/Photos/2026b/z.jpg", "/Shared/s.jpg"}


def test_folders_are_searched_only_once():
    pool = PicturePool(["/Photos/2026"])
    pool.add_scanned("/Photos/2026", ["x.jpg"], [])
    pool.select(["/Photos"])
    assert pool.next_to_scan() == "/Photos"
    pool.add_scanned("/Photos", [], ["2026"])
    assert pool.next_to_scan() is None
    assert show(pool) == "/Photos/2026/x.jpg"


def test_removing_an_unknown_picture_is_harmless(pool):
    pool.remove(Picture("/Photos", "gone.jpg"))


@pytest.mark.parametrize("path", ["/a.jpg", "/Photos/2026/a.jpg"])
def test_picture_from_path(path):
    assert Picture.from_path(path).path == path
    assert Picture.from_path(path).name == "a.jpg"
