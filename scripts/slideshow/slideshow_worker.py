import queue
import random
import tempfile
import threading
from collections import Counter
from dataclasses import dataclass, replace
from pathlib import Path

from scripts.display.load_image import load_image
from scripts.errors import (
    AuthenticationError,
    ImageError,
    NextcloudError,
    PhotoScrollerError,
    RemoteNotFoundError,
)
from scripts.nextcloud.download_file import download_file
from scripts.nextcloud.list_folder import list_folder
from scripts.pictures.filter_pictures import filter_pictures
from scripts.pictures.picture_pool import PicturePool

RETRY_SECONDS = 5
SCAN_ATTEMPTS = 3


@dataclass(frozen=True)
class Event:
    """News for the window. `selected` is the folder that was selected at the time."""

    kind: str  # folders, picture, empty or error
    selected: str
    value: object = None
    image: object = None


class SlideshowWorker:
    """Searches folders and loads pictures in one background thread.

    The window calls next(), previous() and select(), and reads the answers from `events`.
    One picture is always loaded ahead, so that the next one appears at once.
    """

    def __init__(self, session, config, rng=random, retry_seconds=RETRY_SECONDS):
        self.events = queue.Queue()
        self.pool = PicturePool(config.folder, rng)
        self._session = session
        self._config = config
        self._retry_seconds = retry_seconds
        self._commands = queue.Queue()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._wanted = "next"
        self._ready = None
        self._failed_scans = Counter()

    def next(self):
        self._commands.put(("next", None))

    def previous(self):
        self._commands.put(("previous", None))

    def select(self, folder):
        self._commands.put(("select", folder))

    def start(self):
        self._thread.start()

    def stop(self):
        self._commands.put(("stop", None))
        if self._thread.is_alive():
            self._thread.join(timeout=5)

    def scan(self, folder):
        """Search one folder, without its subfolders."""
        files, subfolders = list_folder(self._session, replace(self._config, folder=folder))
        pictures = filter_pictures(files, self._config.extensions)
        self.pool.add_scanned(folder, [picture.name for picture in pictures], subfolders)
        if subfolders:
            self._send("folders", self.pool.folders)

    def _send(self, kind, value=None, image=None):
        self.events.put(Event(kind, self.pool.selected, value, image))

    def _run(self):
        try:
            with tempfile.TemporaryDirectory(
                prefix="photo-scroller-", ignore_cleanup_errors=True
            ) as folder:
                self._config = replace(self._config, download_dir=Path(folder))
                self._loop()
        except Exception as error:  # otherwise the window would wait forever without a word
            self._send("error", f"The slideshow stopped: {error}")

    def _loop(self):
        wait = 0  # seconds, or None to sleep until the next command
        while self._handle_commands(wait):
            try:
                wait = 0 if self._work() else None
            except AuthenticationError:
                raise  # trying again and again could get the account locked
            except PhotoScrollerError as error:
                self._send("error", f"{error}. Trying again...")
                wait = self._retry_seconds

    def _handle_commands(self, wait):
        """Wait for a command, then handle all that arrived. Return False to stop."""
        try:
            command, value = self._commands.get(block=wait != 0, timeout=wait or None)
            while command != "stop":
                if command == "select":
                    self.pool.select(value)
                    self._ready = None
                    command = "next"
                self._wanted = command
                command, value = self._commands.get_nowait()
            return False
        except queue.Empty:
            return True

    def _work(self):
        """Do the most urgent job. Return False if there is nothing left to do."""
        if self._wanted:
            offset = 1 if self._wanted == "next" else -1
            earlier = self.pool.neighbor(offset)
            if earlier:
                image = self._load(earlier)
                if image:
                    self.pool.move(offset)
                    self._deliver(earlier, image)
                return True
            if self._wanted == "previous":
                self._wanted = None
                return True
            if self._ready:
                picture, image = self._ready
                self._ready = None
                self.pool.add_shown(picture)
                self._deliver(picture, image)
                return True
        if not self._ready:
            picture = self.pool.choose()
            if picture:
                image = self._load(picture)
                self._ready = (picture, image) if image else None
                return True
            if self._wanted and not self.pool.searching_selected():
                self._wanted = None
                self._send("empty")
                return True
        folder = self.pool.next_to_scan()
        if folder:
            self._scan_or_skip(folder)
            return True
        return False

    def _deliver(self, picture, image):
        self._wanted = None
        self._send("picture", picture.path, image)

    def _load(self, picture):
        """Return the image, or None after dropping a picture that cannot be shown."""
        path = None
        try:
            path = download_file(
                self._session, replace(self._config, folder=picture.folder), picture.name
            )
            return load_image(path)
        except (ImageError, RemoteNotFoundError):
            self.pool.remove(picture)
            return None
        finally:
            if path:
                path.unlink(missing_ok=True)

    def _scan_or_skip(self, folder):
        """Search a folder; give up on it after a few failures so the others get their turn."""
        try:
            self.scan(folder)
        except AuthenticationError:
            raise
        except NextcloudError as error:
            self._failed_scans[folder] += 1
            gone = isinstance(error, RemoteNotFoundError)
            if gone or self._failed_scans[folder] >= SCAN_ATTEMPTS:
                self.pool.add_scanned(folder, [], [])
            if not gone:
                raise
