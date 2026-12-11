"""Booking editors send the displayed version and retain drafts on conflict."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from auth import Session
from demo import load_demo
from gui.bookings import BookingView, CancellationView
from service import TourService
from services.base import BookingConflict
from storage import JsonStore
from tests.tk_workspace import create_window


class BookingVersionGuiTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        directory = Path(temporary.name)
        load_demo(directory)
        session = Session(directory / "accounts.json")
        session.setup_admin("Tester", "test-private123")
        session.login("Tester", "test-private123")
        self.service = TourService(JsonStore(directory / "tours.json"), session)
        self.service.book("ORDER", "HUE01", dict(name="Khách", email="test@test.vn", phone="0901234567"),
                          [dict(name="Khách", birth_date="1990-01-01")])
        self.window = create_window()
        self.addCleanup(self.window.destroy)
        self.app = SimpleNamespace(root=self.window, session=session, service=self.service,
                                   guard=lambda action: action(), show_booking=lambda: None)

    def page(self, view):
        page = view(self.window, self.app)
        self.app.page = page
        self.app.refresh = page.refresh
        page.pack(fill="both", expand=True)
        page.select_booking("ORDER")
        return page

    def assert_conflict_keeps_draft(self, page, panel):
        self.assertIs(page.draft, panel)
        self.assertTrue(panel.winfo_exists())
        self.assertEqual(panel.reload_button.winfo_manager(), "pack")
        with patch("gui.bookings.messagebox.askyesno", return_value=False):
            panel.reload_button.invoke()
        self.assertIs(page.draft, panel)
        self.assertTrue(panel.winfo_exists())

    def test_amendment_uses_displayed_version_and_keeps_passengers(self):
        page = self.page(BookingView)
        page.records["ORDER"]["version"] = 4
        panel = page.amend()
        panel.passengers.append(dict(name="Khách bổ sung", birth_date="1991-01-01"))
        page.records["ORDER"]["version"] = 5
        with patch.object(self.service, "amend_booking", side_effect=BookingConflict("Đơn đã thay đổi")) as amend:
            panel.save_button.invoke()
        self.assertEqual(amend.call_args.kwargs["expected_version"], 4)
        self.assertEqual(panel.passengers[0]["name"], "Khách bổ sung")
        self.assert_conflict_keeps_draft(page, panel)

    def test_cancel_request_uses_legacy_version_and_keeps_reason(self):
        page = self.page(BookingView)
        page.records["ORDER"].pop("version", None)
        panel = page.request()
        panel.reason.insert(0, "Khách đổi kế hoạch")
        page.records["ORDER"]["version"] = 3
        with patch.object(self.service, "request_cancel", side_effect=BookingConflict("Đơn đã thay đổi")) as request:
            panel.save_button.invoke()
        self.assertEqual(request.call_args.kwargs["expected_version"], 0)
        self.assertEqual(panel.reason.get(), "Khách đổi kế hoạch")
        self.assert_conflict_keeps_draft(page, panel)

    def test_resolution_uses_displayed_version_and_keeps_reason(self):
        self.service.request_cancel("ORDER", "Khách đổi kế hoạch", expected_version=1)
        page = self.page(CancellationView)
        page.records["ORDER"]["version"] = 7
        panel = page.resolve(False)
        panel.reason.insert(0, "Cần xác nhận lại với khách")
        page.records["ORDER"]["version"] = 8
        with patch.object(self.service, "resolve_cancel", side_effect=BookingConflict("Đơn đã thay đổi")) as resolve:
            panel.save_button.invoke()
        self.assertEqual(resolve.call_args.kwargs["expected_version"], 7)
        self.assertEqual(panel.reason.get(), "Cần xác nhận lại với khách")
        self.assert_conflict_keeps_draft(page, panel)
