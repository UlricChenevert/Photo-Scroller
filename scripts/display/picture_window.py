import tkinter as tk

from PIL import ImageTk

from scripts.display.initial_window_size import initial_window_size
from scripts.display.render_view import render_view
from scripts.display.view_state import ViewState

ZOOM_STEP = 1.25


class PictureWindow:
    """Resizable window showing one picture, with zoom and drag."""

    def __init__(self, image, title, max_width, max_height):
        self.image = image
        self.window = tk.Tk()
        self.window.title(f"{title} - Photo Scroller")
        screen = (self.window.winfo_screenwidth(), self.window.winfo_screenheight())
        size = initial_window_size(image.size, screen, max_width, max_height)
        self.window.geometry("{}x{}".format(*size))
        self.canvas = tk.Canvas(self.window, background="black", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.item = self.canvas.create_image(0, 0, anchor="nw")
        self.view = ViewState(image.size, size)
        self.photo = None
        self._pending = None
        self._drag_from = (0, 0)
        self._bind_input()
        self._schedule_redraw()

    def _bind_input(self):
        bind = self.window.bind
        self.canvas.bind("<Configure>", self._on_resize)
        bind("<MouseWheel>", self._on_wheel)  # Windows
        bind("<Button-4>", lambda event: self._zoom(ZOOM_STEP, event.x, event.y))  # Linux
        bind("<Button-5>", lambda event: self._zoom(1 / ZOOM_STEP, event.x, event.y))
        for key in ("<plus>", "<equal>", "<KP_Add>"):
            bind(key, lambda _event: self._zoom(ZOOM_STEP))
        for key in ("<minus>", "<KP_Subtract>"):
            bind(key, lambda _event: self._zoom(1 / ZOOM_STEP))
        bind("<ButtonPress-1>", self._on_press)
        bind("<B1-Motion>", self._on_drag)
        for reset in ("<Key-0>", "<Double-Button-1>"):
            bind(reset, self._on_reset)
        bind("<Escape>", lambda _event: self.window.destroy())

    def show(self, image, title):
        """Replace the picture, keeping the window as it is."""
        self.image = image
        self.window.title(f"{title} - Photo Scroller")
        self.view = ViewState(image.size, self.view.window_size)
        self._schedule_redraw()

    def _on_resize(self, event):
        self.view.resize(event.width, event.height)
        self._schedule_redraw()

    def _on_wheel(self, event):
        self._zoom(ZOOM_STEP ** (event.delta / 120), event.x, event.y)

    def _zoom(self, factor, x=None, y=None):
        self.view.zoom_by(factor, x, y)
        self._schedule_redraw()

    def _on_press(self, event):
        self._drag_from = (event.x, event.y)

    def _on_drag(self, event):
        self.view.pan(event.x - self._drag_from[0], event.y - self._drag_from[1])
        self._drag_from = (event.x, event.y)
        self._schedule_redraw()

    def _on_reset(self, _event):
        self.view.reset()
        self._schedule_redraw()

    def _schedule_redraw(self):
        """Redraw once when idle, however many events arrive before then."""
        if self._pending is None:
            self._pending = self.window.after_idle(self._redraw_now)

    def _redraw_now(self):
        self._pending = None
        self.redraw()

    def redraw(self):
        rendered, offset = render_view(self.image, self.view)
        # self.photo must stay referenced, or Tkinter shows a blank picture.
        self.photo = ImageTk.PhotoImage(rendered, master=self.window)
        self.canvas.itemconfigure(self.item, image=self.photo)
        self.canvas.coords(self.item, *offset)
