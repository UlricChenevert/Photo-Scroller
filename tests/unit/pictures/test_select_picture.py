import random
from datetime import datetime, timezone

import pytest

from scripts.errors import PictureNotFoundError
from scripts.nextcloud.remote_file import RemoteFile
from scripts.pictures.select_picture import select_picture


def day(number):
    return datetime(2026, 1, number, tzinfo=timezone.utc)


FILES = [
    RemoteFile("b.jpg", day(3)),
    RemoteFile("A.jpg", day(1)),
    RemoteFile("c.jpg", None),
]


def test_first_is_alphabetical_ignoring_case():
    assert select_picture(FILES, "first").name == "A.jpg"


def test_newest_uses_modified_date_and_tolerates_missing_dates():
    assert select_picture(FILES, "newest").name == "b.jpg"


def test_newest_when_no_file_has_a_date():
    assert select_picture([RemoteFile("x.jpg")], "newest").name == "x.jpg"


def test_random_can_reach_every_picture():
    rng = random.Random(1)
    seen = {select_picture(FILES, "random", rng=rng).name for _ in range(100)}
    assert seen == {"b.jpg", "A.jpg", "c.jpg"}


def test_name_picks_that_picture():
    assert select_picture(FILES, "name", "c.jpg").name == "c.jpg"


def test_name_not_in_folder():
    with pytest.raises(PictureNotFoundError, match="zebra.jpg"):
        select_picture(FILES, "name", "zebra.jpg")


@pytest.mark.parametrize("mode", ["first", "newest", "random", "name"])
def test_no_pictures(mode):
    with pytest.raises(PictureNotFoundError, match="No pictures"):
        select_picture([], mode, "a.jpg")


def test_unknown_mode():
    with pytest.raises(ValueError, match="best"):
        select_picture(FILES, "best")
