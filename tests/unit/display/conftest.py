import gc

import pytest


@pytest.fixture(autouse=True)
def free_closed_windows():
    """Free each test's windows in this thread.

    Python could otherwise free them later in another test's server thread, where deleting each
    Tkinter picture waits a second for this one, long enough for that test to time out.
    """
    yield
    gc.collect()
