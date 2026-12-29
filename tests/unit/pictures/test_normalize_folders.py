import pytest

from scripts.pictures.normalize_folders import normalize_folders


@pytest.mark.parametrize(
    "folders, expected",
    [
        (["Photos/"], ("/Photos",)),
        ([""], ("/",)),
        (["/B", "/A", "/B/"], ("/B", "/A")),
        (["/Photos/2026", "/Photos", "/Photos2"], ("/Photos", "/Photos2")),
        (["/Photos", "/"], ("/",)),
    ],
)
def test_normalize_folders(folders, expected):
    assert normalize_folders(folders) == expected
