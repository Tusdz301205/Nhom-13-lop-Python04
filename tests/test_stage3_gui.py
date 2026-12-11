"""Đi qua thao tác của nhân viên trên widget thật với kho riêng cho từng ca."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from auth import Session
from demo import load_demo
from gui.app import MainWindow
from gui.discovery import random_dialog, recommendation_dialog
from service import TourService
from storage import JsonStore
from tests.tk_workspace import create_window


class AdvancedViewTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        load_demo(self.folder)
        self.session = Session(self.folder / "accounts.json")
        self.session.setup_admin("Admin", "private-test-123")
        self.session.login("Admin", "private-test-123")
        self.service = TourService(JsonStore(self.folder / "tours.json"), self.session)
        self.root = create_window()
        self.addCleanup(self.root.destroy)
        self.app = MainWindow(self.root, self.service, self.session)
        self.app.home()

    def test_suggested_trip_opens_operational_departure(self):
        self.session.create_user("Staff", "private-test-123")
        self.session.login("Staff", "private-test-123")
        self.app.home()
        self.root.geometry("940x600")
        view = self.app.show("Quản lý Tour")
        dialog = random_dialog(view, "departure")
        self.root.update()
        self.assertEqual(dialog.save_button.cget("text"), "Xem chi tiết đợt")
        dialog.save_button.invoke()
        self.root.update()
        self.assertEqual(self.app.current, "Đợt khởi hành")
        self.assertIn(self.app.page.selected_code, {r["code"] for r in self.service.available_departures()})

    def test_ranked_trip_open_from_results(self):
        dialog = recommendation_dialog(self.app.show("Quản lý Tour"))
        dialog.entries["budget"].insert(0, "500000")
        dialog.save_button.invoke()
        self.root.update()
        def descendants(widget):
            for child in widget.winfo_children():
                yield child
                yield from descendants(child)
        buttons = [w for w in descendants(dialog.body)
                   if w.winfo_class() == "TButton" and w.cget("text").startswith("Xem đợt")]
        self.assertTrue(buttons)
        code = buttons[0].cget("text").split()[-1]
        buttons[0].invoke()
        self.root.update()
        self.assertEqual(self.app.page.selected_code, code)

    def test_cancel_navigation_keeps_suggestion_and_catalog_draft(self):
        view = self.app.show("Quản lý Tour")
        view.select_tour("T-HUE")
        editor = view.edit(True)
        dialog = random_dialog(view, "departure")
        with patch("gui.catalog.messagebox.askyesno", return_value=False):
            dialog.save_button.invoke()
        self.assertTrue(dialog.winfo_exists())
        self.assertIs(view.editor, editor)
        self.assertIs(self.app.page, view)

    def test_primary_actions_reachable_at_supported_window_sizes(self):
        self.root.maxsize(1920, 1080)
        for size in ("940x600", "1024x700", "1280x820", "1920x1080"):
            with self.subTest(size=size):
                self.root.overrideredirect(size == "1920x1080")
                self.root.geometry(size + "+0+0")
                self.root.update()
                self.assertEqual(size, f"{self.root.winfo_width()}x{self.root.winfo_height()}")
                factories = (
                    lambda: recommendation_dialog(self.app.show("Quản lý Tour")),
                    lambda: self.app.show("Thống kê").finance_dialog(),
                    lambda: self.app.show("Đợt khởi hành").departure_calendar(),
                )
                for make in factories:
                    dialog = make()
                    self.root.update()
                    button = dialog.save_button
                    self.assertTrue(button.winfo_ismapped())
                    self.assertLessEqual(button.winfo_rootx() + button.winfo_width(), dialog.winfo_rootx() + dialog.winfo_width())
                    self.assertLessEqual(button.winfo_rooty() + button.winfo_height(), dialog.winfo_rooty() + dialog.winfo_height())
                    dialog.canvas.yview_moveto(1)
                    self.root.update_idletasks()
                    self.assertGreaterEqual(dialog.canvas.yview()[1], 0.99)
                    dialog.destroy()

    def test_profit_scenario_changes_assumption_without_writing_orders(self):
        view = self.app.show("Thống kê")
        before = self.service.store.path.read_bytes()
        dialog = view.finance_dialog()
        dialog.fare.insert(0, "-3")
        dialog.save_button.invoke()
        self.assertIn("không âm", dialog.error.cget("text"))
        dialog.fare.delete(0, "end")
        dialog.fare.insert(0, "800000")
        dialog.save_button.invoke()
        self.root.update()
        self.assertFalse(dialog.error.cget("text"))
        self.assertEqual(before, self.service.store.path.read_bytes())
