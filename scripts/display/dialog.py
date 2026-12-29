import tkinter as tk
from tkinter import ttk

from scripts.display.control_theme import SURFACE


class Dialog:
    """Small dark window in front of the pictures, closed by a button or Esc.

    on_close() is called however it closes, unless the program itself ends.
    """

    def __init__(self, parent, title, on_close):
        self._parent = parent
        self._on_close = on_close
        self.window = tk.Toplevel(parent, background=SURFACE)
        self.window.withdraw()
        self.window.title(title)
        self.window.transient(parent)
        self.window.protocol("WM_DELETE_WINDOW", self.close)
        self.window.bind("<Escape>", lambda _event: self.close())
        self.body = ttk.Frame(self.window, style="Controls.TFrame", padding=18)
        self.body.pack(fill="both", expand=True)

    def add_buttons(self, label, command, style):
        """Cancel, and a button that does something, also with Enter. Returns the latter."""
        row = ttk.Frame(self.body, style="Controls.TFrame")
        row.pack(side="bottom", fill="x", pady=(16, 0))
        action = ttk.Button(row, text=label, command=command, style=style)
        cancel = ttk.Button(row, text="Cancel", command=self.close, style="Controls.TButton")
        for button in (action, cancel):
            button.configure(takefocus=False, padding=(16, 7))
            button.pack(side="right", padx=(8, 0))
        self.window.bind("<Return>", lambda _event: action.invoke())
        return action

    def open(self):
        """Show it over the middle of the picture window and keep clicks inside it."""
        window, parent = self.window, self._parent
        window.update_idletasks()
        x = parent.winfo_rootx() + (parent.winfo_width() - window.winfo_reqwidth()) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - window.winfo_reqheight()) // 2
        window.geometry(f"+{x}+{y}")
        window.deiconify()
        window.wait_visibility()
        window.grab_set()
        window.focus_force()

    def close(self):
        self.window.destroy()
        self._parent.focus_force()
        self._on_close()
