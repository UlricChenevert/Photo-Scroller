from urllib.parse import unquote

from scripts.nextcloud.list_files import request_listing
from scripts.nextcloud.parse_listing import DAV, is_folder, parse_listing, read_responses


def list_folder(session, config):
    """Return the files and the subfolder names directly inside the configured folder."""
    body = request_listing(session, config)
    return parse_listing(body), parse_folders(body)


def parse_folders(body):
    """Names of the subfolders in a WebDAV folder listing."""
    paths = [
        response.findtext(f"{DAV}href", "").rstrip("/")
        for response in read_responses(body)
        if is_folder(response)
    ]
    # The listing includes the folder itself, whose address is the start of all the others.
    itself = min(paths, key=len, default=None)
    return [unquote(path.rsplit("/", 1)[-1]) for path in paths if path != itself]
