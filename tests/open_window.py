import gc
import sys
import time
import tkinter as tk
import warnings

import pytest

# Where the user's mouse cannot reach the window: moving over it would count as activity.
OFF_SCREEN = "+-5000+-5000"


def open_window(create):
    """Return create(), which opens a real window; skip the test where there is no desktop."""
    try:
        return create()
    except tk.TclError as error:
        if sys.platform != "win32":
            pytest.skip(f"no desktop: {error}")
        # Windows always has a desktop, so say what went wrong instead of skipping quietly.
        warnings.warn(f"Opening a window failed, trying once more: {error}")
    gc.collect()
    time.sleep(0.5)
    return create()
