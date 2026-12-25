import random
from dataclasses import dataclass


@dataclass(frozen=True)
class Picture:
    folder: str
    name: str

    @property
    def path(self):
        return join_path(self.folder, self.name)


def join_path(folder, name):
    return f"{folder.rstrip('/')}/{name}"


def is_inside(folder, parent):
    """Whether folder is the parent itself or anywhere below it."""
    return folder == parent or folder.startswith(join_path(parent, ""))


class PicturePool:
    """The folders and pictures found so far, and which picture comes next.

    Only pictures inside the selected folder are chosen, each once before any repeats.
    """

    def __init__(self, base, rng=random):
        self.base = "/" + "/".join(part for part in base.split("/") if part)
        self.selected = self.base
        self.folders = [self.base]
        self._rng = rng
        self._unscanned = [self.base]
        self._pictures = []
        self._start_over()

    def _start_over(self):
        self._shown = set()
        self._history = []
        self._position = -1

    def select(self, folder):
        self.selected = folder
        self._start_over()

    # Searching folders

    def next_to_scan(self):
        """A folder that still has to be searched, preferably inside the selected one."""
        folders = self._unscanned_here() or self._unscanned
        return self._rng.choice(folders) if folders else None

    def searching_selected(self):
        return bool(self._unscanned_here())

    def add_scanned(self, folder, picture_names, subfolder_names):
        subfolders = [join_path(folder, name) for name in subfolder_names]
        self._unscanned.remove(folder)
        self._unscanned += subfolders
        self.folders = sorted(self.folders + subfolders, key=lambda f: f.casefold().split("/"))
        self._pictures += [Picture(folder, name) for name in picture_names]

    def _unscanned_here(self):
        return [folder for folder in self._unscanned if is_inside(folder, self.selected)]

    # Choosing pictures

    def choose(self):
        """A random picture not shown yet, or None if there is none (yet)."""
        pictures = [p for p in self._pictures if is_inside(p.folder, self.selected)]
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
        self._pictures.remove(picture)
        before = self._history[: self._position + 1].count(picture)
        self._history = [shown for shown in self._history if shown != picture]
        self._position -= before
