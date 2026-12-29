import queue

from PIL import Image

from scripts.display.confirm_delete import ConfirmDelete
from scripts.display.describe_folders import describe_folders
from scripts.display.desktop_background import DesktopBackground
from scripts.display.folder_picker import FolderPicker
from scripts.display.icon_button import IconButton
from scripts.display.picture_window import PictureWindow
from scripts.errors import DisplayError, PhotoScrollerError

POLL_MILLISECONDS = 50


class SlideshowWindow(PictureWindow):
    """Picture window that moves on by itself, with folder, slideshow, trash and desktop buttons."""

    def __init__(self, worker, max_width, max_height, seconds_per_picture, save_folders):
        blank = Image.new("RGB", (max_width, max_height))
        self.dialog = None
        super().__init__(blank, "Loading", max_width, max_height)
        self.worker = worker
        self.selected = worker.pool.selected
        self.paused = False
        self.current = None  # path of the picture on screen
        self.background = DesktopBackground()
        self.on_desktop = False
        self._save_folders = save_folders
        self._deleting = None
        self._delay = round(seconds_per_picture * 1000)
        self._timer = None
        self._add_slideshow_controls()
        bind = self.window.bind
        bind("<Right>", lambda _event: self.go_next())
        bind("<Left>", lambda _event: self.go_previous())
        bind("<space>", lambda _event: self.toggle_pause())
        bind("<Delete>", lambda _event: self.ask_to_delete())
        bind("<Map>", self._on_map)
        self._poll()

    def _add_slideshow_controls(self):
        left, center, right = self.controls.left, self.controls.center, self.controls.right
        self.status = self.controls.status
        self.status.configure(text="Loading...")
        self.folder_button = IconButton(left, "folder", "Choose folders", self.choose_folders)
        self.folder_button.configure(compound="left")
        self.folder_button.pack(side="left")
        self._name_folders()
        self.previous_button = IconButton(center, "previous", "Previous (Left)", self.go_previous)
        self.pause_button = IconButton(
            center, "pause", "Pause (Space)", self.toggle_pause, style="Primary.TButton"
        )
        self.next_button = IconButton(center, "next", "Next (Right)", self.go_next)
        for button in (self.previous_button, self.pause_button, self.next_button):
            button.pack(side="left", padx=3)
        self.trash_button = IconButton(right, "trash", "Move to trash (Delete)", self.ask_to_delete)
        self.desktop_button = IconButton(
            right, "desktop", "Play on the desktop", self.enter_desktop
        )
        if DesktopBackground.is_supported():
            self.desktop_button.pack(side="right")
        self.trash_button.pack(side="right")
        self.controls.keep_clicks()
        # Wide enough for the three groups of buttons.
        self.window.minsize(*(round(self.window.winfo_fpixels(side)) for side in ("330p", "180p")))

    def _name_folders(self):
        self.folder_button.configure(text=f"  {describe_folders(self.selected)}")

    def controls_busy(self):
        """Keep the controls while a dialog is open."""
        return self.dialog is not None

    def _on_dialog_closed(self):
        self.dialog = None

    # Moving on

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
        if self.view.zoom > 1 or self.dialog:
            self._start_timer()  # someone is looking closely, or deciding about this picture
        else:
            self.go_next()

    # Choosing folders

    def choose_folders(self):
        if not self.dialog:
            self.dialog = FolderPicker(
                self.window,
                self.selected,
                request=self.worker.list_subfolders,
                on_done=self._play_from,
                on_close=self._on_dialog_closed,
            )

    def _play_from(self, folders):
        if set(folders) == set(self.selected):
            return
        self._stop_timer()
        self.selected = folders
        self.current = None
        self._name_folders()
        self.status.configure(text="Loading...")
        self.worker.select(folders)
        try:
            self._save_folders(folders)
        except PhotoScrollerError as error:
            self._report_problem(f"The folders will not be remembered. {error}")

    # Deleting

    def ask_to_delete(self):
        path = self.current
        if self.dialog or not path or path == self._deleting:
            return

        def delete():
            self._deleting = path
            self.status.configure(text="Moving to the trash...")
            self.worker.delete(path)

        self.dialog = ConfirmDelete(self.window, path, delete, self._on_dialog_closed)

    # Desktop mode

    def enter_desktop(self):
        """Play as the desktop background, until the window is opened from the taskbar."""
        if self.on_desktop or not self.current:
            return
        if not self._show_on_desktop(self.image):
            return
        if self.fullscreen:
            self.toggle_fullscreen()
        self.view.reset()  # the slideshow waits while zoomed in
        if self.paused:
            self.toggle_pause()
        self.on_desktop = True
        self.window.iconify()

    def leave_desktop(self):
        self.on_desktop = False
        self.background.restore()

    def _show_on_desktop(self, image):
        screen = (self.window.winfo_screenwidth(), self.window.winfo_screenheight())
        try:
            self.background.show(image, screen)
        except DisplayError as error:
            self._report_problem(str(error))
            return False
        return True

    def _on_map(self, event):
        # Children report here too, and leaving full screen maps the window just before.
        if event.widget is self.window and self.on_desktop and self.window.state() != "iconic":
            self.leave_desktop()

    def show(self, image, title):
        super().show(image, title)
        if self.on_desktop:
            self._show_on_desktop(image)

    # News from the worker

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
        if event.kind == "subfolders":
            if isinstance(self.dialog, FolderPicker):
                self.dialog.add_subfolders(*event.value)
        elif event.kind == "error":
            self._report_problem(event.value)
        elif event.kind in ("deleted", "delete_failed"):
            self._deleting = None
            if event.kind == "deleted":
                self.status.configure(text=self.current or "")
            else:
                self._report_problem(event.value)
        elif event.selected != self.selected:
            pass  # from before other folders were chosen
        elif event.kind == "picture":
            self.current = event.value
            self.show(event.image, event.value.rsplit("/", 1)[-1])
            self.status.configure(text=event.value)
            self._start_timer()
        elif event.kind == "empty":
            self.current = None
            self.show(Image.new("RGB", (1, 1)), "No pictures")
            self._report_problem(f"No pictures found in {', '.join(self.selected)}")

    def _report_problem(self, text):
        self.status.configure(text=text)
        self.auto_hide.wake()  # the message is in the controls, which may be hidden
