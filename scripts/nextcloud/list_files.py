from scripts.nextcloud.build_dav_url import build_dav_url
from scripts.nextcloud.check_response import check_response
from scripts.nextcloud.network_errors import network_errors
from scripts.nextcloud.parse_listing import parse_listing

REQUESTED_PROPERTIES = (
    '<?xml version="1.0"?><d:propfind xmlns:d="DAV:"><d:prop>'
    "<d:resourcetype/><d:getlastmodified/></d:prop></d:propfind>"
)


def request_listing(session, config):
    """Ask the server what is directly inside the configured folder; return its raw answer."""
    with network_errors(config):
        response = session.request(
            "PROPFIND",
            build_dav_url(config),
            data=REQUESTED_PROPERTIES,
            headers={"Depth": "1", "Content-Type": "application/xml"},
            timeout=config.timeout_seconds,
            allow_redirects=False,
        )
    check_response(response, f"folder '{config.folder}'")
    return response.content


def list_files(session, config):
    """List the files directly inside the configured folder."""
    return parse_listing(request_listing(session, config))
