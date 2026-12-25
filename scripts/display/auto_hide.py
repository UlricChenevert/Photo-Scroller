class AutoHide:
    """Calls hide() after a time without mouse or keyboard activity, and show() on the next one."""

    def __init__(self, window, milliseconds, show, hide, is_busy):
        self._window = window
        self._milliseconds = milliseconds
        self._show = show
        self._hide = hide
        self._is_busy = is_busy  # True keeps the controls visible, e.g. while a list is open
        self._hidden = False
        self._timer = None
        self._pointer = window.winfo_pointerxy()
        window.bind_all("<Motion>", self._on_motion, add="+")
        for activity in ("<ButtonPress>", "<MouseWheel>", "<KeyPress>"):
            window.bind_all(activity, lambda _event: self.wake(), add="+")
        self.wake()

    def wake(self):
        """Show the controls and start the idle time again."""
        self._stop_timer()
        self._timer = self._window.after(self._milliseconds, self._on_timer)
        if self._hidden:
            self._hidden = False
            self._show()

    def hide_now(self):
        self._stop_timer()
        if not self._hidden:
            self._hidden = True
            self._hide()

    def _on_motion(self, event):
        # Hiding something under a resting pointer also reports a motion, which must not count.
        pointer = (event.x_root, event.y_root)
        if pointer != self._pointer:
            self._pointer = pointer
            self.wake()

    def _on_timer(self):
        self._timer = None
        if self._is_busy():
            self.wake()
        else:
            self.hide_now()

    def _stop_timer(self):
        if self._timer is not None:
            self._window.after_cancel(self._timer)
            self._timer = None
