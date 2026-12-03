"""One Tk interpreter per test process and an independent window for each test."""
import atexit
from functools import cache
import tkinter as tk

import ttkbootstrap


@cache
def _test_root():
    root = tk.Tk()
    root.withdraw()
    ttkbootstrap.Style("litera")
    atexit.register(root.destroy)
    return root


def create_window():
    return tk.Toplevel(_test_root())
