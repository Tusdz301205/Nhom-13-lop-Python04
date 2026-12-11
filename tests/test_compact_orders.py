"""Protect compact order navigation against draft loss during resize."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from tkinter import messagebox
from auth import Session
from demo import load_demo
from service import TourService
from storage import JsonStore
from tests.tk_workspace import create_window
from gui.bookings import BookingView, CancellationView, layout_orders


class CompactOrderTests(unittest.TestCase):
    def test_switch_and_resize_keep_exact_amendment_and_filters(self):
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder)
            load_demo(directory)
            session = Session(directory / "accounts.json")
            session.setup_admin("Test", "password123")
            session.login("Test", "password123")
            service = TourService(JsonStore(directory / "tours.json"), session)
            service.book("ORDER", "HUE01",
                         dict(name="Nguyễn khách hàng tên dài", email="test@test.vn", phone="0901234567"),
                         [dict(name="Khách", birth_date="1990-01-01")])
            window = create_window()
            try:
                app = SimpleNamespace(root=window, session=session, service=service, guard=lambda fn: fn(),
                                      show_booking=lambda: None)
                page = BookingView(window, app)
                page.pack(fill="both", expand=True)
                window.geometry("740x600")
                window.update()
                page.select_booking("ORDER")
                self.assertTrue(page.compact)
                self.assertEqual(page.list_panel.winfo_manager(), "")
                draft = page.amend()
                draft.person_name.insert(0, "Tên bản nháp chưa lưu")
                page.show_order_list()
                self.assertIs(page.draft, draft)
                page.open_order_detail()
                self.assertEqual(draft.person_name.get(), "Tên bản nháp chưa lưu")
                layout_orders(page, 1000)
                layout_orders(page, 740)
                self.assertIs(page.draft, draft)
                self.assertEqual(page.selected_code, "ORDER")
                self.assertEqual(draft.save_button.winfo_exists(), 1)
                with patch.object(messagebox, "askyesno", return_value=False):
                    self.assertFalse(page.can_leave())
                self.assertEqual(len(service.list_bookings()[0]["passengers"]), 1)
                page.destroy()
                service.request_cancel("ORDER", "Lý do khách đề nghị hủy rất dài " * 30, expected_version=1)
                page = CancellationView(window, app)
                page.pack(fill="both", expand=True)
                window.update()
                page.select_booking("ORDER")
                self.assertTrue(page.detail_mode)
                self.assertEqual(page.detail_card.winfo_manager(), "grid")
                page.show_order_list()
                self.assertEqual(page.table.selected(), "ORDER")
            finally:
                window.destroy()
