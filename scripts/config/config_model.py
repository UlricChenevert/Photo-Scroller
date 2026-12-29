from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Config:
    server_url: str
    username: str
    user_id: str
    app_password: str = field(repr=False)
    folder: str
    timeout_seconds: float
    picture_mode: str
    picture_name: str
    extensions: tuple[str, ...]
    download_dir: Path
    display_enabled: bool
    max_width: int
    max_height: int
    seconds_per_picture: float = 8
    more_folders: tuple[str, ...] = ()  # played by the slideshow as well as `folder`

    @property
    def folders(self):
        return (self.folder, *self.more_folders)
