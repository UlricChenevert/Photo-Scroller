import pytest

from scripts.display.describe_folders import describe_folders


@pytest.mark.parametrize(
    "folders, text",
    [
        (("/",), "All files"),
        (("/Photos/2026",), "2026"),
        (("/Photos", "/Shared"), "2 folders"),
        (("/" + "x" * 40,), "x" * 21 + "…"),
    ],
)
def test_describe_folders(folders, text):
    assert describe_folders(folders) == text
