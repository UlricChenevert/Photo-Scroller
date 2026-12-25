import tkinter as tk
from tkinter import ttk

from scripts.display.control_theme import BORDER


class ControlBar(ttk.Frame):
    """Bar over the bottom of the picture: a status line, then left, center and right controls.

    It covers the picture instead of shrinking it, so the picture stays still when the bar hides.
    """

    def __init__(self, window):
        super().__init__(window, style="Controls.TFrame")
        tk.Frame(self, background=BORDER, height=1).pack(fill="x")
        self.status = ttk.Label(self, style="Status.TLabel", anchor="w")
        self.status.pack(fill="x", padx=12, pady=(10, 0))
        row = ttk.Frame(self, style="Controls.TFrame")
        row.pack(fill="x", padx=12, pady=(6, 10))
        # Equal outer columns keep the center controls in the middle.
        row.columnconfigure((0, 2), weight=1, uniform="side")
        self.left, self.center, self.right = (
            ttk.Frame(row, style="Controls.TFrame") for _ in range(3)
        )
        self.left.grid(row=0, column=0, sticky="ew")
        self.center.grid(row=0, column=1, padx=8)
        self.right.grid(row=0, column=2, sticky="e")

    def show(self):
        self.place(relx=0, rely=1, relwidth=1, anchor="sw")

    def hide(self):
        self.place_forget()

    def keep_clicks(self):
        """Stop clicks on the bar from also dragging or zooming the picture behind it."""
        window = str(self.winfo_toplevel())
        widgets = [self]
        while widgets:
            widget = widgets.pop()
            widget.bindtags([tag for tag in widget.bindtags() if tag != window])
            widgets += widget.winfo_children()
