import pytest
import requests

from scripts.errors import AuthenticationError, NextcloudError, RemoteNotFoundError
from scripts.nextcloud.check_response import check_response


def response(status, **headers):
    result = requests.Response()
    result.status_code = status
    result.headers.update(headers)
    return result


@pytest.mark.parametrize("status", [200, 207])
def test_success_passes(status):
    check_response(response(status), "folder '/Photos'")


@pytest.mark.parametrize(
    "status, error, message",
    [
        (401, AuthenticationError, "app password"),
        (403, NextcloudError, "not allowed"),
        (404, RemoteNotFoundError, "folder '/Photos'"),
        (429, NextcloudError, "too many"),
        (503, NextcloudError, "maintenance"),
        (500, NextcloudError, "500"),
    ],
)
def test_failures_are_readable(status, error, message):
    with pytest.raises(error, match=message):
        check_response(response(status), "folder '/Photos'")


def test_redirect_points_at_server_url_setting():
    with pytest.raises(NextcloudError, match="https://new.example.com.*server_url"):
        check_response(response(301, Location="https://new.example.com/x"), "folder")
