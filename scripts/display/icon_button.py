from tkinter import ttk

from PIL import ImageTk

from scripts.display.control_theme import TEXT
from scripts.display.draw_icon import draw_icon
from scripts.display.tooltip import Tooltip

ICON_POINTS = 13.5  # 18 pixels on an unscaled Windows display


class IconButton(ttk.Button):
    """Flat button with an icon, named by a tooltip."""

    def __init__(self, parent, icon, label, command, style="Controls.TButton"):
        # No keyboard focus: Space would press the button as well as pause the slideshow.
        super().__init__(parent, command=command, style=style, takefocus=False)
        self.tooltip = Tooltip(self, label)
        self.set(icon, label)

    def set(self, icon, label):
        size = round(self.winfo_fpixels(f"{ICON_POINTS}p"))
        # self.icon must stay referenced, or Tkinter shows a blank button.
        self.icon = ImageTk.PhotoImage(draw_icon(icon, size, TEXT), master=self)
        self.configure(image=self.icon)
        self.tooltip.text = label
