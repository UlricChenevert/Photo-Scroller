from tkinter import ttk

from PIL import ImageTk

from scripts.display.control_theme import ACCENT, MUTED
from scripts.display.dialog import Dialog
from scripts.display.draw_icon import draw_icon
from scripts.pictures.folder_paths import is_inside, split_path
from scripts.pictures.normalize_folders import normalize_folders

HINT = "Click a folder to choose it. Its subfolders are included."


class FolderPicker(Dialog):
    """Tree of all folders on the server with a checkbox each.

    Subfolders are only fetched when needed: request(folder) asks for them, and the answer
    arrives later through add_subfolders().
    """

    def __init__(self, parent, selected, request, on_done, on_close):
        super().__init__(parent, "Choose folders", on_close)
        self.chosen = set(selected)
        self._request = request
        self._on_done = on_done
        self._requested = set()
        ttk.Label(self.body, text="Play pictures from", style="Title.TLabel").pack(anchor="w")
        self.hint = ttk.Label(self.body, text=HINT, style="Status.TLabel")
        self.hint.pack(anchor="w", pady=(4, 10))
        self.done_button = self.add_buttons("Play", self._done, "Primary.TButton")
        self._build_tree()
        self._insert("", "/", "All files")
        self._open("/")
        self._refresh()
        self.open()

    def _build_tree(self):
        size = round(self.window.winfo_fpixels("12p"))
        # These must stay referenced, or Tkinter shows blanks.
        self._images = {
            state: ImageTk.PhotoImage(draw_icon(icon, size, color), master=self.window)
            for state, icon, color in (
                ("chosen", "checked", ACCENT),
                ("included", "checked", MUTED),
                ("free", "unchecked", MUTED),
            )
        }
        frame = ttk.Frame(self.body, style="Controls.TFrame")
        frame.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(
            frame, show="tree", selectmode="browse", height=12, style="Folders.Treeview"
        )
        self.tree.column("#0", width=round(self.window.winfo_fpixels("300p")))
        scrollbar = ttk.Scrollbar(frame, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)
        self.tree.bind("<<TreeviewOpen>>", lambda _event: self._open(self.tree.focus()))
        self.tree.bind("<ButtonRelease-1>", self._on_click)
        self.tree.bind("<Double-Button-1>", lambda _event: "break")  # two clicks, not open/close
        self.tree.bind("<space>", lambda _event: self.toggle(self.tree.focus()))

    def _insert(self, parent, folder, text):
        self.tree.insert(parent, "end", iid=folder, text=f"  {text}")
        self.tree.insert(folder, "end", iid=f"loading:{folder}", text="  Loading...")

    def _open(self, folder):
        self.tree.item(folder, open=True)
        if self.tree.exists(f"loading:{folder}") and folder not in self._requested:
            self._requested.add(folder)
            self._request(folder)

    def add_subfolders(self, folder, subfolders):
        """Fill in a folder; None means that it could not be opened."""
        if folder not in self._requested or not self.tree.exists(f"loading:{folder}"):
            return
        if subfolders is None:
            self._requested.discard(folder)  # opening it again tries again
            self.tree.item(folder, open=False)
            self.hint.configure(text=f"Could not open {folder}. Open it again to retry.")
            return
        self.tree.delete(f"loading:{folder}")
        for path in subfolders:
            self._insert(folder, path, split_path(path)[1])
        for path in sorted(self.chosen - set(subfolders) - {"/"}):
            if split_path(path)[0] == folder:  # shown, so that it can be unchecked
                self.tree.insert(folder, "end", iid=path, text=f"  {split_path(path)[1]} (not found)")
        for path in subfolders:
            if any(chosen != path and is_inside(chosen, path) for chosen in self.chosen):
                self._open(path)
        self._refresh()

    def _on_click(self, event):
        if "indicator" not in self.tree.identify_element(event.x, event.y):
            self.toggle(self.tree.identify_row(event.y))

    def toggle(self, folder):
        if not folder.startswith("/"):
            return  # empty space, or a "Loading..." line
        around = [chosen for chosen in self.chosen if chosen != folder and is_inside(folder, chosen)]
        if around:
            self.hint.configure(text=f"Already included, because {around[0]} is chosen.")
            return
        self.hint.configure(text=HINT)
        if folder in self.chosen:
            self.chosen.remove(folder)
        else:
            self.chosen = set(normalize_folders([*self.chosen, folder]))
        self._refresh()

    def state_of(self, folder):
        if folder in self.chosen:
            return "chosen"
        return "included" if any(is_inside(folder, c) for c in self.chosen) else "free"

    def _refresh(self):
        count = len(self.chosen)
        self.done_button.configure(
            text=f"Play {count} folders" if count > 1 else "Play",
            state="normal" if count else "disabled",
        )
        waiting = [""]
        while waiting:
            for item in self.tree.get_children(waiting.pop()):
                if item.startswith("/"):
                    self.tree.item(item, image=self._images[self.state_of(item)])
                    waiting.append(item)

    def _done(self):
        self._on_done(tuple(sorted(self.chosen, key=str.casefold)))
        self.close()
