"""Các đường vào tìm chuyến/đơn phải đúng vai trò và không làm mất ngữ cảnh."""
from pathlib import Path
import tempfile
import unittest
import tkinter as tk
from tkinter import ttk
from unittest.mock import patch

from auth import Session
from gui.app import MainWindow
from published_catalog import open_tour_store
from service import TourService
from tests.tk_workspace import create_window


def descendants(parent):
    for widget in parent.winfo_children():
        yield widget
        yield from descendants(widget)


class TaskNavigationTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = Path(directory.name)
        self.session = Session(path / "accounts.json")
        self.session.setup_admin("DemoAdmin", "test-password")
        self.session.login("DemoAdmin", "test-password")
        self.session.create_user("DemoUser", "test-password")
        self.session.logout()
        self.root = create_window()
        self.addCleanup(self.root.destroy)
        self.app = MainWindow(self.root, TourService(open_tour_store(path), self.session), self.session)

    def login(self, user):
        self.app.login_username.insert(0, user)
        self.app.login_password.insert(0, "test-password")
        self.app.login_button.invoke()
        self.root.update()

    def test_dashboard_one_click_to_day_destination_price_for_both_roles(self):
        for user, admin in (("DemoAdmin", True), ("DemoUser", False)):
            with self.subTest(user=user):
                self.login(user)
                app = self.app
                self.assertEqual(app.locations["Đơn đăng ký"][0], app.locations["Yêu cầu hủy"][0])
                self.assertEqual(app.locations["Tài khoản"][0], "Quản trị" if admin else "Cá nhân")
                self.assertEqual("Thống kê" in app.nav_buttons, admin)
                if not admin:
                    self.assertIsNone(app.show("Thống kê"))
                button = next(w for w in descendants(app.content)
                              if isinstance(w, ttk.Button) and w.cget("text") == "Tra cứu chuyến")
                button.invoke()
                self.root.update()
                self.assertEqual(app.current, "Đợt khởi hành")
                page = app.page
                self.assertTrue(page.day.winfo_ismapped())
                for field in ("destination", "min_price", "max_price"):
                    self.assertTrue(page.filters[field].winfo_ismapped())
                app.go_back()
                self.assertEqual(app.current, "Tổng quan")
                app.logout()

    def test_reopen_filters_does_not_clear_input_rebuild_page_or_bypass_leave_guard(self):
        self.login("DemoAdmin")
        app = self.app
        page = app.show("Đợt khởi hành")
        self.root.update()
        query = page.filters["destination"]
        query.insert(0, "Huế")
        page.filters["max_price"].insert(0, "2000000")
        before = list(app.previous)
        with patch.object(page, "can_leave", return_value=False):
            app.open_trip_search()
            self.root.update()
            self.assertIs(app.page, page)
            self.assertEqual(app.previous, before)
            self.assertTrue(query.winfo_ismapped())
            self.assertEqual(query.get(), "Huế")
            self.assertEqual(page.filters["max_price"].get(), "2000000")
            app.find_button.invoke()
            self.root.update()
            self.assertTrue(page.filters_area.winfo_ismapped())
            app.go_back()
            self.assertIs(app.page, page)

    def test_sidebar_headings_fit_small_window_at_150_percent(self):
        initial = self.root.tk.call("tk", "scaling")
        self.addCleanup(lambda: self.root.tk.call("tk", "scaling", initial))
        self.root.tk.call("tk", "scaling", 144 / 72)
        self.root.geometry("940x600")
        self.login("DemoAdmin")
        for window in ("940x600", "1280x720", "940x600"):
            self.root.geometry(window)
            self.root.update()
            labels = [w for w in descendants(self.app.sidebar)
                      if isinstance(w, (tk.Label, tk.Button)) and w.winfo_ismapped()]
            self.assertGreaterEqual(len(labels), 12)
            for widget in labels:
                with self.subTest(window=window, text=widget.cget("text")):
                    self.assertLessEqual(widget.winfo_reqwidth(), widget.winfo_width() + 1)
