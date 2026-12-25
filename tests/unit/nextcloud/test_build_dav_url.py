import pytest

from scripts.nextcloud.build_dav_url import build_dav_url

ROOT = "https://cloud.example.com/remote.php/dav/files/sam"


@pytest.mark.parametrize("folder", ["Photos", "/Photos", "/Photos/", "//Photos//"])
def test_folder_slashes_do_not_matter(make_config, folder):
    assert build_dav_url(make_config(folder=folder)) == f"{ROOT}/Photos/"


@pytest.mark.parametrize("folder", ["", "/"])
def test_root_folder(make_config, folder):
    assert build_dav_url(make_config(folder=folder)) == f"{ROOT}/"


def test_file_in_folder(make_config):
    assert build_dav_url(make_config(), "a.jpg") == f"{ROOT}/Photos/a.jpg"


def test_special_characters_are_encoded(make_config):
    url = build_dav_url(make_config(folder="/My Photos/été"), "50% #1?.jpg")
    assert url == f"{ROOT}/My%20Photos/%C3%A9t%C3%A9/50%25%20%231%3F.jpg"


def test_server_under_subpath(make_config):
    url = build_dav_url(make_config(server_url="https://example.com/nextcloud"))
    assert url == "https://example.com/nextcloud/remote.php/dav/files/sam/Photos/"


def test_uses_user_id_not_login_name(make_config):
    url = build_dav_url(make_config(username="sam@example.com", user_id="sam 1"))
    assert "/files/sam%201/" in url
