"""Errors whose message is meant to be shown to the user as is."""


class PhotoScrollerError(Exception):
    """Base for every expected failure."""


class ConfigError(PhotoScrollerError):
    """A setting is missing or wrong."""


class NextcloudError(PhotoScrollerError):
    """The server could not be reached or gave an unusable answer."""


class AuthenticationError(NextcloudError):
    """The server rejected the username or app password."""


class RemoteNotFoundError(NextcloudError):
    """The folder or file does not exist on the server."""


class PictureNotFoundError(PhotoScrollerError):
    """The folder has no picture that matches the settings."""


class ImageError(PhotoScrollerError):
    """The downloaded file is not a readable picture."""


class DisplayError(PhotoScrollerError):
    """The picture window could not be opened."""
