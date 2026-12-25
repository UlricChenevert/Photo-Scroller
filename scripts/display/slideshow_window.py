import queue
from tkinter import ttk

from PIL import Image

from scripts.display.icon_button import IconButton
from scripts.display.picture_window import PictureWindow

POLL_MILLISECONDS = 50


class SlideshowWindow(PictureWindow):
    """Picture window that moves on by itself, with a folder list and slideshow buttons."""

    def __init__(self, worker, max_width, max_height, seconds_per_picture):
        blank = Image.new("RGB", (max_width, max_height))
        super().__init__(blank, "Loading", max_width, max_height)
        self.worker = worker
        self.selected = worker.pool.selected
        self.paused = False
        self._delay = round(seconds_per_picture * 1000)
        self._timer = None
        self._add_slideshow_controls(worker.pool.folders)
        self.window.bind("<Right>", lambda _event: self.go_next())
        self.window.bind("<Left>", lambda _event: self.go_previous())
        self.window.bind("<space>", lambda _event: self.toggle_pause())
        self._poll()

    def _add_slideshow_controls(self, folders):
        left, center = self.controls.left, self.controls.center
        self.status = self.controls.status
        self.status.configure(text="Loading...")
        self.folder_list = ttk.Combobox(
            left, values=folders, state="readonly", width=30, style="Controls.TCombobox"
        )
        self.folder_list.set(self.selected)
        self.folder_list.bind("<<ComboboxSelected>>", self._on_folder)
        self.folder_list.bind("<Escape>", lambda _event: self.canvas.focus_set())
        self.folder_list.pack(side="left")
        self.previous_button = IconButton(center, "previous", "Previous (Left)", self.go_previous)
        self.pause_button = IconButton(
            center, "pause", "Pause (Space)", self.toggle_pause, style="Primary.TButton"
        )
        self.next_button = IconButton(center, "next", "Next (Right)", self.go_next)
        for button in (self.previous_button, self.pause_button, self.next_button):
            button.pack(side="left", padx=3)
        self.controls.keep_clicks()

    def controls_busy(self):
        """Keep the controls while the folder list is open."""
        popdown = self.window.tk.call("ttk::combobox::PopdownWindow", self.folder_list)
        return bool(self.window.tk.call("winfo", "ismapped", popdown))

    def go_next(self):
        self._stop_timer()
        self.worker.next()

    def go_previous(self):
        self._stop_timer()
        self.worker.previous()
        self._start_timer()  # there may be no previous picture to restart it

    def toggle_pause(self):
        self.paused = not self.paused
        if self.paused:
            self.pause_button.set("play", "Resume (Space)")
        else:
            self.pause_button.set("pause", "Pause (Space)")
        self._start_timer()

    def _on_folder(self, _event):
        self._stop_timer()
        self.selected = self.folder_list.get()
        self.status.configure(text="Loading...")
        self.folder_list.selection_clear()
        self.canvas.focus_set()  # so that the arrow keys change the picture, not the folder
        self.worker.select(self.selected)

    def _start_timer(self):
        self._stop_timer()
        if not self.paused:
            self._timer = self.window.after(self._delay, self._on_timer)

    def _stop_timer(self):
        if self._timer is not None:
            self.window.after_cancel(self._timer)
            self._timer = None

    def _on_timer(self):
        self._timer = None
        if self.view.zoom > 1:
            self._start_timer()  # someone is looking closely
        else:
            self.go_next()

    def _poll(self):
        """Tkinter may only be used from its own thread, so the worker's news is fetched here."""
        self.window.after(POLL_MILLISECONDS, self._poll)
        while True:
            try:
                event = self.worker.events.get_nowait()
            except queue.Empty:
                return
            self._handle(event)

    def _handle(self, event):
        if event.kind == "folders":
            self.folder_list.configure(values=event.value)
        elif event.kind == "error":
            self._report_problem(event.value)
        elif event.selected != self.selected:
            pass  # from before another folder was selected
        elif event.kind == "picture":
            self.show(event.image, event.value.rsplit("/", 1)[-1])
            self.status.configure(text=event.value)
            self._start_timer()
        elif event.kind == "empty":
            self.show(Image.new("RGB", (1, 1)), "No pictures")
            self._report_problem(f"No pictures found in {self.selected}")

    def _report_problem(self, text):
        self.status.configure(text=text)
        self.auto_hide.wake()  # the message is in the controls, which may be hidden
