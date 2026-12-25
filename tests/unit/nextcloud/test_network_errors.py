import pytest
import requests

from scripts.errors import NextcloudError
from scripts.nextcloud.network_errors import network_errors


@pytest.mark.parametrize(
    "error, message",
    [
        (requests.ConnectTimeout(), "Could not connect"),
        (requests.ConnectionError(), "Could not connect"),
        (requests.ReadTimeout(), "did not answer within 5 s"),
        (requests.exceptions.SSLError("self-signed"), "secure connection.*self-signed"),
        (requests.exceptions.ChunkedEncodingError(), "interrupted"),
        (requests.exceptions.InvalidURL("bad port"), "bad port"),
    ],
)
def test_each_problem_has_its_own_message(make_config, error, message):
    with pytest.raises(NextcloudError, match=message):
        with network_errors(make_config()):
            raise error


def test_other_errors_pass_through(make_config):
    with pytest.raises(KeyError):
        with network_errors(make_config()):
            raise KeyError("bug")
