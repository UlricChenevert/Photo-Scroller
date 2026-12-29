import random
from dataclasses import dataclass

from scripts.pictures.folder_paths import is_inside, join_path, split_path
from scripts.pictures.normalize_folders import normalize_folders


@dataclass(frozen=True)
class Picture:
    folder: str
    name: str

    @classmethod
    def from_path(cls, path):
        return cls(*split_path(path))

    @property
    def path(self):
        return join_path(self.folder, self.name)


class PicturePool:
    """The folders and pictures found so far, and which picture comes next.

    Only pictures inside the selected folders are chosen, each once before any repeats.
    """

    def __init__(self, folders, rng=random):
        self._rng = rng
        self._known = set()
        self._unscanned = []
        self._pictures = []
        self.select(folders)

    def _start_over(self):
        self._shown = set()
        self._history = []
        self._position = -1

    def select(self, folders):
        self.selected = normalize_folders(folders)
        self._add_folders(self.selected)
        self._start_over()

    def _add_folders(self, folders):
        new = [folder for folder in folders if folder not in self._known]
        self._known.update(new)
        self._unscanned += new

    # Searching folders

    def next_to_scan(self):
        """A selected folder, or one below it, that still has to be searched."""
        folders = self._unscanned_here()
        return self._rng.choice(folders) if folders else None

    def searching_selected(self):
        return bool(self._unscanned_here())

    def add_scanned(self, folder, picture_names, subfolder_names):
        self._unscanned.remove(folder)
        self._add_folders(join_path(folder, name) for name in subfolder_names)
        self._pictures += [Picture(folder, name) for name in picture_names]

    def _unscanned_here(self):
        return [folder for folder in self._unscanned if self._is_selected(folder)]

    def _is_selected(self, folder):
        return any(is_inside(folder, selected) for selected in self.selected)

    # Choosing pictures

    def choose(self):
        """A random picture not shown yet, or None if there is none (yet)."""
        pictures = [p for p in self._pictures if self._is_selected(p.folder)]
        fresh = [picture for picture in pictures if picture not in self._shown]
        if not fresh and pictures and not self.searching_selected():
            self._shown.clear()
            fresh = [picture for picture in pictures if picture != self.neighbor(0)] or pictures
        return self._rng.choice(fresh) if fresh else None

    def neighbor(self, offset):
        """The picture this many steps from the current one in the history, or None."""
        index = self._position + offset
        return self._history[index] if 0 <= index < len(self._history) else None

    def move(self, offset):
        self._position += offset

    def add_shown(self, picture):
        self._history.append(picture)
        self._position = len(self._history) - 1
        self._shown.add(picture)

    def remove(self, picture):
        """Forget a picture that is gone or cannot be opened."""
        if picture in self._pictures:
            self._pictures.remove(picture)
        before = self._history[: self._position + 1].count(picture)
        self._history = [shown for shown in self._history if shown != picture]
        self._position -= before
