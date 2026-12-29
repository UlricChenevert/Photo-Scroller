import tkinter as tk

from PIL import ImageTk

from scripts.display.auto_hide import AutoHide
from scripts.display.control_bar import ControlBar
from scripts.display.control_theme import apply_control_theme
from scripts.display.icon_button import IconButton
from scripts.display.initial_window_size import initial_window_size
from scripts.display.render_view import render_view
from scripts.display.view_state import ViewState

ZOOM_STEP = 1.25
HIDE_MILLISECONDS = 10_000


class PictureWindow:
    """Resizable window showing one picture, with zoom, drag and controls that hide when idle."""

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
        self._build_controls(title)
        self.auto_hide = AutoHide(
            self.window,
            HIDE_MILLISECONDS,
            show=self._show_controls,
            hide=self._hide_controls,
            is_busy=self.controls_busy,
        )
        self._bind_input()
        self._schedule_redraw()

    def _build_controls(self, title):
        apply_control_theme(self.window)
        self.controls = ControlBar(self.window)
        self.controls.status.configure(text=title)
        self.fullscreen_button = IconButton(
            self.controls.right, "fullscreen", "Full screen (F11)", self.toggle_fullscreen
        )
        self.fullscreen_button.pack(side="right")
        self._button_shows_exit = False
        self.controls.keep_clicks()
        self.controls.show()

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
        bind("<Escape>", self._on_escape)
        # For all widgets, because the controls ignore the window's own bindings.
        self.window.bind_all("<F11>", lambda _event: self.toggle_fullscreen())

    def show(self, image, title):
        """Replace the picture, keeping the window as it is."""
        self.image = image
        self.window.title(f"{title} - Photo Scroller")
        self.view = ViewState(image.size, self.view.window_size)
        self._schedule_redraw()

    @property
    def fullscreen(self):
        return bool(self.window.attributes("-fullscreen"))

    def toggle_fullscreen(self):
        if self.controls_busy():
            return  # it would come in front of an open dialog
        self.window.attributes("-fullscreen", not self.fullscreen)
        self._update_fullscreen_button()
        self.auto_hide.wake()

    def _update_fullscreen_button(self):
        if self.fullscreen == self._button_shows_exit:
            return
        self._button_shows_exit = self.fullscreen
        if self._button_shows_exit:
            self.fullscreen_button.set("exit_fullscreen", "Exit full screen (F11)")
        else:
            self.fullscreen_button.set("fullscreen", "Full screen (F11)")

    def controls_busy(self):
        """Whether the controls are in use and must stay visible."""
        return False

    def _show_controls(self):
        self.controls.show()
        self.canvas.configure(cursor="")

    def _hide_controls(self):
        self.controls.hide()
        # Otherwise the arrow keys could still change a control that nobody sees.
        self.canvas.focus_set()
        if self.fullscreen:
            self.canvas.configure(cursor="none")

    def _on_escape(self, _event):
        if self.fullscreen:
            self.toggle_fullscreen()
        else:
            self.window.destroy()

    def _on_resize(self, event):
        self.view.resize(event.width, event.height)
        self._update_fullscreen_button()  # Linux switches a moment later, or by its own shortcut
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
