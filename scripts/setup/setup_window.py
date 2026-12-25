import gc
import queue
import threading
import tkinter as tk
from tkinter import filedialog, ttk

from scripts.display.enable_high_dpi import enable_high_dpi
from scripts.errors import ConfigError, DisplayError, PhotoScrollerError
from scripts.setup.normalize_server_url import normalize_server_url
from scripts.setup.picture_choices import PICTURE_CHOICES
from scripts.setup.setup_answers import SetupAnswers

ERROR_COLOR = "#b00020"


def ask_in_window(start, sign_in, check):
    """Ask for all settings in a window; return the checked answers, or None if cancelled."""
    enable_high_dpi()
    try:
        setup = SetupWindow(start, sign_in, check)
    except tk.TclError as error:
        raise DisplayError(f"Could not open a window: {error}") from None
    setup.window.mainloop()
    result = setup.result
    # Tkinter objects must be freed here: a background thread doing it could crash the program.
    del setup
    gc.collect()
    return result


class SetupWindow:
    """The setup form. Network work runs in background threads that never touch Tkinter."""

    def __init__(self, start, sign_in, check):
        self.window = tk.Tk()
        self.result = None
        self.closed = False
        self.link = ""
        self._login = start  # the server, login and password known to belong together
        self._sign_in = sign_in
        self._check = check
        self._events = queue.SimpleQueue()
        self._cancelled = None  # set while a background job runs; identifies that job
        self._build(start)
        self._show_login()
        self._after_id = self.window.after(50, self._poll)

    # Layout

    def _build(self, start):
        self.window.title("Photo Scroller setup")
        self.window.resizable(False, False)
        self.window.protocol("WM_DELETE_WINDOW", self.close)
        self.window.bind("<Escape>", lambda _: self.close())
        frame = ttk.Frame(self.window, padding=16)
        frame.grid()
        frame.columnconfigure(1, weight=1)

        self.server = self._entry(frame, 0, "Nextcloud address", start.server_url)
        self.status = ttk.Label(frame)
        self.status.grid(row=1, column=1, sticky="w", pady=4)
        buttons = ttk.Frame(frame)
        buttons.grid(row=2, column=1, sticky="w")
        self.browser_button = ttk.Button(
            buttons, text="Sign in with browser", command=self._browser_clicked
        )
        self.browser_button.grid(row=0, column=0)
        self.copy_button = ttk.Button(
            buttons, text="Copy link", command=self._copy_link, state="disabled"
        )
        self.copy_button.grid(row=0, column=1, padx=6)
        self.manual_button = ttk.Button(
            buttons, text="Enter an app password instead", command=self._show_manual
        )
        self.manual_button.grid(row=0, column=2)

        self.manual = ttk.Frame(frame)
        self.manual.columnconfigure(1, weight=1)
        self.username = self._entry(self.manual, 0, "Login name", start.username)
        self.password = self._entry(self.manual, 1, "App password", "")
        self.password.configure(show="\N{BULLET}")
        hint = "Create one in Nextcloud under Settings > Security."
        if start.app_password:
            hint += " Leave empty to keep the current one."
        ttk.Label(self.manual, text=hint).grid(row=2, column=1, sticky="w")

        ttk.Separator(frame).grid(row=4, column=0, columnspan=3, sticky="ew", pady=12)
        self.folder = self._entry(frame, 5, "Photo folder on Nextcloud", start.folder)
        self._label(frame, 6, "What to show")
        self.mode = ttk.Combobox(frame, values=list(PICTURE_CHOICES.values()), state="readonly")
        self.mode.current(list(PICTURE_CHOICES).index(start.picture_mode))
        self.mode.grid(row=6, column=1, sticky="ew", pady=4)
        self.mode.bind("<<ComboboxSelected>>", lambda _: self._update_picture_name())
        self.picture_name = self._entry(frame, 7, "Picture name", start.picture_name)
        self._update_picture_name()
        self.download = self._entry(frame, 8, "Download folder", start.download_directory)
        self.browse_button = ttk.Button(frame, text="Browse...", command=self._browse)
        self.browse_button.grid(row=8, column=2, padx=(6, 0))

        width = int(self.window.winfo_fpixels("1i") * 5.5)
        self.message = ttk.Label(frame, wraplength=width)
        self.message.grid(row=9, column=0, columnspan=3, sticky="w", pady=8)
        buttons = ttk.Frame(frame)
        buttons.grid(row=10, column=0, columnspan=3, sticky="e")
        self.save_button = ttk.Button(buttons, text="Save", command=self._save, default="active")
        self.save_button.grid(row=0, column=0, padx=6)
        self.cancel_button = ttk.Button(buttons, text="Cancel", command=self.close)
        self.cancel_button.grid(row=0, column=1)
        self.server.focus_set()

    def _label(self, frame, row, text):
        ttk.Label(frame, text=text).grid(row=row, column=0, sticky="w", padx=(0, 12), pady=4)

    def _entry(self, frame, row, label, value):
        self._label(frame, row, label)
        entry = ttk.Entry(frame, width=46)
        entry.insert(0, value)
        entry.grid(row=row, column=1, sticky="ew", pady=4)
        entry.bind("<Return>", lambda _: self._save())
        return entry

    # What the user sees

    def _show_login(self):
        signed_in = self._login.app_password and self._login.username
        text = f"Signed in as {self._login.username}" if signed_in else "Not signed in yet"
        self.status.configure(text=text)

    def _show_message(self, text, error=False):
        self.message.configure(text=text, foreground=ERROR_COLOR if error else "")

    def _show_manual(self):
        self.manual.grid(row=3, column=0, columnspan=3, sticky="ew", pady=(8, 0))
        self.username.focus_set()

    def _update_picture_name(self):
        named = self._selected_mode() == "name"
        self.picture_name.configure(state="normal" if named else "disabled")

    def _selected_mode(self):
        return list(PICTURE_CHOICES)[self.mode.current()]

    def _browse(self):
        folder = filedialog.askdirectory(parent=self.window, title="Download folder")
        if folder:
            self.download.delete(0, "end")
            self.download.insert(0, folder)

    def _copy_link(self):
        self.window.clipboard_clear()
        self.window.clipboard_append(self.link)

    # Actions

    def _browser_clicked(self):
        if self._cancelled:
            self._finish()
            self._show_message("Sign-in cancelled.")
            return
        try:
            server = normalize_server_url(self.server.get())
        except ConfigError as error:
            self._show_message(str(error), error=True)
            return
        sign_in, events, cancelled = self._sign_in, self._events, threading.Event()

        def work():
            result = sign_in(server, lambda url: events.put((cancelled, "link", url)), cancelled)
            return (server, *result) if result else None

        self._start(cancelled, "signed in", work, "Contacting the server ...")
        self.browser_button.configure(text="Cancel sign-in", state="normal")

    def _save(self):
        if self._cancelled:
            return
        try:
            answers = self._collect()
        except ConfigError as error:
            self._show_message(str(error), error=True)
            return
        check = self._check

        def work():
            check(answers)
            return answers

        self._start(threading.Event(), "saved", work, "Checking with the server ...")

    def _collect(self):
        server = normalize_server_url(self.server.get())
        username, password = self._login.username, ""
        if self.manual.winfo_manager():
            username, password = self.username.get().strip(), self.password.get().strip()
        return SetupAnswers(
            server_url=server,
            username=username,
            app_password=password or self._login.password_for(server, username),
            folder=self.folder.get().strip() or "/",
            picture_mode=self._selected_mode(),
            picture_name=self.picture_name.get().strip(),
            download_directory=self.download.get().strip(),
        )

    # Background work

    def _start(self, cancelled, done, work, message):
        self._cancelled = cancelled
        self._show_message(message)
        for button in (self.save_button, self.browser_button, self.manual_button):
            button.configure(state="disabled")
        events = self._events

        def run():
            try:
                events.put((cancelled, done, work()))
            except PhotoScrollerError as error:
                events.put((cancelled, "failed", str(error)))
            except Exception as error:  # otherwise the window would wait forever
                events.put((cancelled, "failed", f"Something went wrong: {error}"))

        threading.Thread(target=run, daemon=True).start()

    def _finish(self):
        self._cancelled.set()
        self._cancelled = None
        for button in (self.save_button, self.browser_button, self.manual_button):
            button.configure(state="normal")
        self.browser_button.configure(text="Sign in with browser")
        self.copy_button.configure(state="disabled")

    def _poll(self):
        while not self.closed and not self._events.empty():
            job, kind, value = self._events.get()
            if job is self._cancelled:  # anything else belongs to a cancelled job
                self._handle(kind, value)
        if not self.closed:
            self._after_id = self.window.after(50, self._poll)

    def _handle(self, kind, value):
        if kind == "link":
            self.link = value
            self.copy_button.configure(state="normal")
            self._show_message(
                "Click Grant access in your browser. If it did not open, use Copy link."
            )
            return
        self._finish()
        if kind == "failed":
            self._show_message(value, error=True)
        elif kind == "saved":
            self.result = value
            self.close()
        elif value:
            self._use_login(*value)

    def _use_login(self, server, username, password):
        self._login = SetupAnswers(server, username, password)
        self.manual.grid_remove()
        self.password.delete(0, "end")
        self.username.delete(0, "end")
        self.username.insert(0, username)
        self._show_login()
        self._show_message("Signed in. Choose what to show, then save.")
        self.window.lift()

    def close(self):
        if self.closed:
            return
        self.closed = True
        if self._cancelled:
            self._cancelled.set()
        self.window.after_cancel(self._after_id)
        self.window.destroy()
