from tkinter import ttk

SURFACE = "#14171c"
RAISED = "#1f242c"
HOVER = "#2c333e"
BORDER = "#2f3641"
TEXT = "#e8ebf0"
MUTED = "#9ba4b3"
ACCENT = "#2f6fed"
ACCENT_HOVER = "#4a84f5"
DANGER = "#c93c3c"
DANGER_HOVER = "#de5050"


def apply_control_theme(window):
    """Dark, flat look for the picture controls, the same on every system."""
    style = ttk.Style(window)
    style.theme_use("clam")  # the Windows theme ignores most colors
    style.configure("Controls.TFrame", background=SURFACE)
    style.configure("Status.TLabel", background=SURFACE, foreground=MUTED)
    _button(style, "Controls.TButton", SURFACE, HOVER)
    _button(style, "Primary.TButton", ACCENT, ACCENT_HOVER)
    _button(style, "Danger.TButton", DANGER, DANGER_HOVER)
    style.configure("Title.TLabel", background=SURFACE, foreground=TEXT, font="TkHeadingFont")
    style.configure(
        "Folders.Treeview",
        background=RAISED,
        fieldbackground=RAISED,
        foreground=TEXT,
        bordercolor=BORDER,
        lightcolor=RAISED,
        darkcolor=RAISED,
        rowheight=round(window.winfo_fpixels("21p")),
    )
    style.map(
        "Folders.Treeview", background=[("selected", HOVER)], foreground=[("selected", TEXT)]
    )
    style.configure(
        "Vertical.TScrollbar",
        background=HOVER,
        troughcolor=RAISED,
        bordercolor=RAISED,
        lightcolor=HOVER,
        darkcolor=HOVER,
        arrowcolor=MUTED,
    )
    style.map("Vertical.TScrollbar", background=[("disabled", RAISED), ("active", BORDER)])


def _button(style, name, color, hover):
    style.configure(
        name,
        background=color,
        foreground=TEXT,
        bordercolor=color,
        lightcolor=color,
        darkcolor=color,
        focuscolor=color,
        relief="flat",
        padding=7,
    )
    states = [("pressed", color), ("active", hover)]
    parts = ("background", "bordercolor", "lightcolor", "darkcolor")
    style.map(
        name,
        foreground=[("disabled", MUTED)],
        **{part: [("disabled", RAISED), *states] for part in parts},
    )
