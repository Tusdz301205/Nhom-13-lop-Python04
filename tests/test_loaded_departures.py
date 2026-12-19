"""Tính đúng số chỗ có thể nhận đăng ký khi đọc lại kho cũ."""
from datetime import datetime, timedelta
import unittest

from gui.widgets import departure_summary
from published_catalog import load_published_references
from tests import test_stage3_gui as fixtures
from tests.test_task_navigation import descendants


class LoadedDeparturesTests(unittest.TestCase):
    setUp = fixtures.AdvancedViewTests.setUp

    def test_past_open_record_is_history_even_with_unoccupied_seats(self):
        trip = self.service.available_departures()[0]
        self.service.now = lambda: datetime.fromisoformat(trip["starts_at"])
        before = self.service.store.path.read_bytes()
        page = self.app.show("Đợt khởi hành")
        self.root.update()
        code = trip["code"]
        self.assertEqual(page.records[code]["status"], "open")
        self.assertFalse(page.records[code]["bookable"])
        self.assertNotIn("Còn ", departure_summary(page.records[code]))
        self.assertIn("Đã khởi hành", departure_summary(page.records[code]))
        labels = [str(w.cget("text")) for w in descendants(page.detail_panel) if "text" in w.keys()]
        self.assertNotIn("Mở bán", labels)
        self.assertNotIn("CHỖ CÒN NHẬN", labels)
        for status, seats, expected in (("Tất cả", True, []), ("Mở bán", False, []),
                                        ("Đã khởi hành", False, [code]), ("Tất cả", False, [code])):
            page.status_filter.set(status)
            page.only_seats.set(seats)
            page.refresh()
            self.assertEqual(list(page.records), expected)
        self.assertEqual(self.service.store.path.read_bytes(), before)

    def test_seat_filter_agrees_with_booking_for_closed_cancelled_and_open(self):
        first = self.service.available_departures()[0]
        start = datetime.fromisoformat(first["starts_at"])
        for offset, code in enumerate(("CLOSED", "CANCEL"), 1):
            self.service.create_departure(code, first["tour_code"], (start + timedelta(days=offset)).isoformat(), 5)
        self.service.cancel_departure("CANCEL", "Đợt thử đã hủy")
        before = self.service.store.path.read_bytes()
        page = self.app.show("Đợt khởi hành")
        self.assertEqual(len(page.records), 3)
        page.only_seats.set(True)
        page.refresh()
        self.assertEqual(set(page.records), {r["code"] for r in self.service.available_departures()})
        self.assertEqual(list(page.records), [first["code"]])
        self.assertEqual(self.service.store.path.read_bytes(), before)

    def test_group_cruise_capacity_is_reference_only(self):
        self.assertEqual(load_published_references()["SG-GT"]["max_guests"], 20)
        self.assertFalse(any(r["tour_code"] == "SG-GT" for r in self.service.search()))
