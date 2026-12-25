import tkinter as tk

from scripts.display.control_theme import BORDER, RAISED, TEXT

GAP = 8


class Tooltip:
    """Names a button above it, once the pointer has rested on it for a moment."""

    def __init__(self, button, text, milliseconds=500):
        self.text = text
        self.tip = None
        self._button = button
        self._milliseconds = milliseconds
        self._timer = None
        button.bind("<Enter>", self._on_enter, add="+")
        for event in ("<Leave>", "<ButtonPress>", "<Unmap>"):
            button.bind(event, lambda _event: self._hide(), add="+")

    def _on_enter(self, _event):
        self._hide()
        self._timer = self._button.after(self._milliseconds, self._show)

    def _show(self):
        self._timer = None
        window = self._button.winfo_toplevel()
        self.tip = tk.Label(
            window,
            text=self.text,
            background=RAISED,
            foreground=TEXT,
            highlightbackground=BORDER,
            highlightthickness=1,
            padx=8,
            pady=4,
        )
        width = self.tip.winfo_reqwidth()
        left = self._button.winfo_rootx() - window.winfo_rootx()
        middle = left + (self._button.winfo_width() - width) // 2
        x = max(GAP, min(middle, window.winfo_width() - width - GAP))
        y = self._button.winfo_rooty() - window.winfo_rooty() - GAP
        self.tip.place(x=x, y=y, anchor="sw")

    def _hide(self):
        if self._timer is not None:
            self._button.after_cancel(self._timer)
            self._timer = None
        if self.tip is not None:
            self.tip.destroy()
            self.tip = None
