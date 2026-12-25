import pytest

from scripts.nextcloud.safe_filename import safe_filename


@pytest.mark.parametrize(
    "name, expected",
    [
        ("cat.jpg", "cat.jpg"),
        ("été 50% #1.jpg", "été 50% #1.jpg"),
        ("..\\..\\evil.jpg", ".._.._evil.jpg"),
        ("../evil.jpg", ".._evil.jpg"),
        ("C:evil.jpg", "C_evil.jpg"),
        ('a<b>|"?*\n.jpg', "a_b______.jpg"),
        ("trailing.jpg. ", "trailing.jpg"),
        ("CON.jpg", "_CON.jpg"),
        ("nul", "_nul"),
        ("..", "picture"),
        ("", "picture"),
    ],
)
def test_result_is_a_plain_windows_filename(name, expected):
    assert safe_filename(name) == expected


def test_long_names_keep_their_extension():
    result = safe_filename("x" * 400 + ".jpg")
    assert len(result) <= 150
    assert result.endswith(".jpg")
