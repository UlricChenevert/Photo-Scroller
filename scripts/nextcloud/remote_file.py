from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class RemoteFile:
    name: str
    modified: datetime | None = None
