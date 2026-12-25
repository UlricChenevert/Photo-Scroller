from tkinter import ttk

SURFACE = "#14171c"
RAISED = "#1f242c"
HOVER = "#2c333e"
BORDER = "#2f3641"
TEXT = "#e8ebf0"
MUTED = "#9ba4b3"
ACCENT = "#2f6fed"
ACCENT_HOVER = "#4a84f5"


def apply_control_theme(window):
    """Dark, flat look for the picture controls, the same on every system."""
    style = ttk.Style(window)
    style.theme_use("clam")  # the Windows theme ignores most colors
    style.configure("Controls.TFrame", background=SURFACE)
    style.configure("Status.TLabel", background=SURFACE, foreground=MUTED)
    _button(style, "Controls.TButton", SURFACE, HOVER)
    _button(style, "Primary.TButton", ACCENT, ACCENT_HOVER)
    style.configure(
        "Controls.TCombobox",
        fieldbackground=RAISED,
        background=RAISED,
        foreground=TEXT,
        arrowcolor=MUTED,
        bordercolor=BORDER,
        lightcolor=RAISED,
        darkcolor=RAISED,
        insertcolor=TEXT,
        padding=(8, 5),
        arrowsize=14,
    )
    style.map(
        "Controls.TCombobox",
        fieldbackground=[("active", HOVER), ("readonly", RAISED)],
        background=[("active", HOVER)],
        bordercolor=[("focus", ACCENT)],
        arrowcolor=[("active", TEXT)],
        # The chosen folder is always "selected" text, which should not look highlighted.
        selectbackground=[("active", HOVER), ("readonly", RAISED)],
        selectforeground=[("readonly", TEXT)],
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
    # The open folder list is a classic widget, which only follows these options.
    for option, value in (
        ("background", RAISED),
        ("foreground", TEXT),
        ("selectBackground", ACCENT),
        ("selectForeground", "white"),
        ("borderWidth", 0),
        ("highlightThickness", 0),
    ):
        window.option_add(f"*TCombobox*Listbox.{option}", value)


def _button(style, name, color, hover):
    style.configure(
        name,
        background=color,
        bordercolor=color,
        lightcolor=color,
        darkcolor=color,
        focuscolor=color,
        relief="flat",
        padding=7,
    )
    states = [("pressed", color), ("active", hover)]
    style.map(
        name, **{part: states for part in ("background", "bordercolor", "lightcolor", "darkcolor")}
    )
