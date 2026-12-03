"""Responsive transitions retain booking drafts and departure selection."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from auth import Session
from demo import load_demo
from gui.booking_wizard import BookingWizard
from gui.departures import DepartureView
from gui.design import install_theme
from service import TourService
from storage import JsonStore
from tests.tk_workspace import create_window


class ResponsiveBookingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        data = Path(self.temp.name)
        load_demo(data)
        session = Session(data / "accounts.json")
        session.setup_admin("Tester", "test-private123")
        session.login("Tester", "test-private123")
        self.window = create_window()
        self.addCleanup(self.window.destroy)
        install_theme(self.window)
        self.app = SimpleNamespace(root=self.window, session=session,
                                   service=TourService(JsonStore(data / "tours.json"), session),
                                   guard=lambda action: action())

    def test_booking_resizes_without_recreating_contact_fields(self):
        page = BookingWizard(self.window, self.app, "HUE01")
        page.pack(fill="both", expand=True)
        page.next()
        entry = page.entries["name"]
        entry.insert(0, "Tên hành khách dài được giữ khi đổi kích thước")
        for width, expected in ((1000, 1), (720, 0), (1000, 1)):
            self.window.geometry(f"{width}x700")
            self.window.update()
            right = page.guest_rows.master.master
            self.assertEqual(int(right.grid_info()["column"]), expected)
            self.assertIs(page.entries["name"], entry)
            self.assertTrue(entry.get().startswith("Tên hành khách"))
        self.assertFalse(self.app.service.list_bookings())

    def test_departure_compact_switch_retains_selection(self):
        page = DepartureView(self.window, self.app)
        page.pack(fill="both", expand=True)
        page.open_departure("HUE01")
        self.window.geometry("720x700")
        self.window.update()
        self.assertTrue(page.compact)
        page.change_view(False)
        self.window.update()
        self.assertTrue(page.table.winfo_ismapped())
        self.assertFalse(page.detail_panel.winfo_ismapped())
        page.change_view(True)
        self.window.update()
        self.assertEqual(page.selected_code, "HUE01")
        self.assertTrue(page.detail_panel.winfo_ismapped())
        self.window.geometry("1000x700")
        self.window.update()
        self.assertFalse(page.compact)
        self.assertTrue(page.table.winfo_ismapped())
        self.assertTrue(page.detail_panel.winfo_ismapped())
