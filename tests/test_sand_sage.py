"""Regression checks for Tk style resolution, contextual search and report exports."""
import csv
import json
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from tkinter import ttk
from types import SimpleNamespace
from unittest.mock import patch

from auth import Session
from demo import load_demo
from gui.design import install_theme, search_bar, SURFACE
from gui.reports import ReportView
from service import TourService
from storage import JsonStore
from tests.tk_workspace import create_window


class SandSageTests(unittest.TestCase):
    def setUp(self):
        try:
            self.window = create_window()
        except tk.TclError:
            self.skipTest("Cần màn hình Tk.")
        self.addCleanup(self.window.destroy)
        self.window.withdraw()
        self.style = install_theme(self.window)

    def test_native_primary_style_survives_widget_construction(self):
        button = ttk.Button(self.window, style="Primary.TButton", text="Lưu")
        self.assertEqual(str(button.cget("style")), "Primary.TButton")
        self.assertEqual(self.style.layout(str(button.cget("style")))[0][0], "Sand.primary")
        self.assertEqual(self.style.lookup("Primary.TButton", "foreground").upper(), SURFACE)
        button.state(["disabled"])
        self.assertNotEqual(self.style.lookup("Primary.TButton", "foreground", ["disabled"]).upper(), SURFACE)

    def test_clear_search_observer_sees_current_value(self):
        observed = []
        entry = search_bar(self.window, "Tìm tour", lambda: observed.append(entry.get()))
        entry.insert(0, "Huế")
        entry.clear_search()
        self.assertEqual(observed, ["Huế", ""])

    def test_filtered_period_exports_identical_rows_to_csv_and_json(self):
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder)
            load_demo(directory)
            session = Session(directory / "accounts.json")
            session.setup_admin("DieuHanh", "test-private-123")
            session.login("DieuHanh", "test-private-123")
            service = TourService(JsonStore(directory / "tours.json"), session)
            notices = []
            app = SimpleNamespace(session=session, service=service, root=self.window, toast=notices.append)
            view = ReportView(self.window, app)
            for term, expected in (("không-tồn-tại", 0), ("HUE01", 1)):
                view.query.clear_search()
                view.query.insert(0, term)
                self.assertEqual(len(view.rows), expected)
                for kind in ("csv", "json"):
                    dest = directory / ("filtered." + kind)
                    with patch("gui.reports.filedialog.asksaveasfilename", return_value=str(dest)):
                        view.export(kind)
                    with dest.open(encoding="utf-8-sig", newline="") as stream:
                        rows = list(csv.DictReader(stream)) if kind == "csv" else json.load(stream)
                    self.assertEqual([r["code"] for r in rows], [r["code"] for r in view.rows])
            self.assertEqual(len(notices), 4)
