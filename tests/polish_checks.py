"""Exercise keyboard, filter validation and reflow on a real Tk window with an isolated store."""
import argparse
import ctypes
import json
import tempfile
import tkinter as tk
from pathlib import Path
from tkinter import ttk
from auth import Session
from demo import load_demo
from gui.app import MainWindow
from gui.design import PRIMARY, MUTED, MUTED_ON_SAND, SURFACE, BACKGROUND, TEXT
from main import enable_windows_dpi
from service import TourService
from storage import JsonStore


def contrast(a, b):
    def luminance(color):
        rgb = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        linear = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in rgb]
        return sum(v * weight for v, weight in zip(linear, (.2126, .7152, .0722)))
    light, dark = sorted((luminance(a), luminance(b)), reverse=True)
    return round((light + .05) / (dark + .05), 2)


def exercise(output, percent):
    enable_windows_dpi()
    root = tk.Tk()
    root.tk.call("tk", "scaling", 96 * percent / 100 / 72)
    failures = []
    root.report_callback_exception = lambda kind, error, tb: failures.append(str(error))
    report = dict(tk_test_percent=percent, measured_tk_scaling=root.tk.call("tk", "scaling"),
                  windows_dpi=ctypes.windll.user32.GetDpiForWindow(root.winfo_id()), sizes=[])
    try:
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            load_demo(folder)
            session = Session(folder / "accounts.json")
            session.setup_admin("Test", "private-123")
            service = TourService(JsonStore(folder / "tours.json"), session)
            app = MainWindow(root, service, session)
            root.geometry("940x600")
            root.update()
            button = app.login_button
            for state in ("active", "pressed", "focus", "disabled"):
                button.state([state])
                root.update_idletasks()
                assert button.instate([state])
                button.state(["!" + state])
            before = button.winfo_rooty()
            button.focus_force()
            button.event_generate("<Return>")
            root.update()
            assert app.login_error.cget("text") and button.winfo_rooty() == before
            assert button.winfo_rooty() + button.winfo_height() <= root.winfo_rooty() + root.winfo_height()
            report["primary_height_px"] = button.winfo_height()
            assert 38 <= button.winfo_height() <= 44, report
            session.login("Test", "private-123")
            app.home()
            page = app.show("Thống kê")
            for size in ("1280x820", "1024x700", "940x600"):
                root.geometry(size)
                root.update()
                app.focus_search()
                root.update()
                assert root.focus_get() == page.query
                page.query.insert(0, "z" * 240)
                assert not page.rows
                page.query.clear_search()
                assert page.rows
                page.month.insert(0, "2026-99")
                previous = page.rows.copy()
                assert not page.apply_period() and page.rows == previous
                root.update()
                assert page.period_error.winfo_ismapped() and page.month.get() == "2026-99"
                page.month.delete(0, "end")
                assert page.apply_period()
                page.metric.current(2)
                page.draw()
                page.notebook.select(1)
                root.update()
                fraction = page.table.tree.xview()
                report["sizes"].append(dict(size=size, table_visible_fraction=fraction))
                page.notebook.select(0)
            assert not failures, failures
            report["contrast"] = {a+"/"+b: contrast(a,b) for a,b in [(TEXT,SURFACE),(MUTED,SURFACE),(MUTED_ON_SAND,BACKGROUND),(SURFACE,PRIMARY)]}
            assert min(report["contrast"].values()) >= 4.5
    finally:
        root.destroy()
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("PASS",percent)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("percent", type=int, choices=(100, 125, 150))
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    exercise(args.output, args.percent)
