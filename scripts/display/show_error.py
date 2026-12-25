import tkinter as tk
from tkinter import messagebox


def show_error(message, offer_setup=False):
    """Show an error dialog; True if the user wants to open setup.

    Does nothing when no desktop is available.
    """
    try:
        window = tk.Tk()
    except tk.TclError:
        return False
    window.withdraw()
    if offer_setup:
        question = f"{message}\n\nOpen setup to change your settings?"
        answer = messagebox.askyesno("Photo Scroller", question, icon="error")
    else:
        messagebox.showerror("Photo Scroller", message)
        answer = False
    window.destroy()
    return answer
