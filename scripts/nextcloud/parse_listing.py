from datetime import timezone
from email.utils import parsedate_to_datetime
from urllib.parse import unquote
from xml.etree import ElementTree

from scripts.errors import NextcloudError
from scripts.nextcloud.remote_file import RemoteFile

DAV = "{DAV:}"


def read_responses(body):
    """Return the entries of a WebDAV folder listing."""
    try:
        root = ElementTree.fromstring(body)
    except ElementTree.ParseError:
        root = None
    if root is None or root.tag != f"{DAV}multistatus":
        raise NextcloudError("The server did not answer like Nextcloud. Check server_url")

    return list(root.iter(f"{DAV}response"))


def is_folder(response):
    return response.find(f".//{DAV}collection") is not None


def parse_listing(body):
    """Turn a WebDAV folder listing into files, leaving out folders."""
    files = []
    for response in read_responses(body):
        if is_folder(response):
            continue
        name = unquote(response.findtext(f"{DAV}href", "").rsplit("/", 1)[-1])
        if name:
            files.append(RemoteFile(name, _modified(response)))
    return files


def _modified(response):
    for element in response.iter(f"{DAV}getlastmodified"):
        try:
            date = parsedate_to_datetime(element.text or "")
        except ValueError:
            continue
        return date if date.tzinfo else date.replace(tzinfo=timezone.utc)
    return None
