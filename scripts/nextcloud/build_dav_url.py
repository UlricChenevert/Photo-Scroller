from urllib.parse import quote


def build_dav_url(config, filename=None):
    """WebDAV address of the configured folder, or of one file inside it."""
    segments = [config.user_id, *(part for part in config.folder.split("/") if part)]
    path = "/".join(quote(segment, safe="") for segment in segments)
    ending = quote(filename, safe="") if filename else ""
    return f"{config.server_url}/remote.php/dav/files/{path}/{ending}"
