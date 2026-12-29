from scripts.nextcloud.request_ocs import request_ocs


def has_trash(session, config):
    """Whether deleted files can be restored, because the server's trash is switched on."""
    data = request_ocs(session, config, "cloud/capabilities", "the server's features")
    capabilities = data.get("capabilities")
    files = capabilities.get("files") if isinstance(capabilities, dict) else None
    return isinstance(files, dict) and files.get("undelete") is True
