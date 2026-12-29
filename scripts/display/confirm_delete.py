from tkinter import ttk

from scripts.display.dialog import Dialog
from scripts.pictures.folder_paths import split_path


class ConfirmDelete(Dialog):
    """Asks before a picture is moved to the server's trash."""

    def __init__(self, parent, path, on_confirm, on_close):
        super().__init__(parent, "Move to trash", on_close)
        self._on_confirm = on_confirm
        folder, name = split_path(path)
        text = (
            f"From {folder} on Nextcloud, for everyone who shares it. "
            "You can restore it from the trash in Nextcloud."
        )
        for style, line in (("Title.TLabel", f"Move {name} to the trash?"), ("Status.TLabel", text)):
            label = ttk.Label(self.body, text=line, style=style)
            label.configure(wraplength=round(parent.winfo_fpixels("290p")))
            label.pack(anchor="w", pady=(0, 6))
        self.delete_button = self.add_buttons("Move to trash", self._confirm, "Danger.TButton")
        self.open()

    def _confirm(self):
        self._on_confirm()
        self.close()
