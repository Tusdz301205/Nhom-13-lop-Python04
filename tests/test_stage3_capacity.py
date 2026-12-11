"""Ngưỡng sức chứa và cập nhật đồng nhất sau các giao dịch đặt/giảm/hủy."""
from datetime import datetime
import unittest

from services.capacity import departure_state
from tests import test_service as baseline
from tests import test_stage3_gui as views


def children(widget):
    for child in widget.winfo_children():
        yield child
        yield from children(child)


class CapacityTests(unittest.TestCase):
    setUp = baseline.ServiceTests.setUp

    def test_percent_boundaries_and_operational_precedence(self):
        row = dict(capacity=100, tour_active=True, status="open", starts_at="2027-01-01T08:00")
        for used, label in ((0, "Bình thường"), (79, "Bình thường"), (80, "Sắp đầy"),
                            (89, "Sắp đầy"), (90, "Gần hết chỗ"), (99, "Gần hết chỗ"), (100, "Hết chỗ")):
            with self.subTest(used=used):
                state = departure_state(dict(row, remaining=100-used), self.service.now())
                self.assertEqual(state["capacity_label"], label)
                self.assertEqual(state["capacity_warning"], used >= 80)
                self.assertEqual(state["bookable"], used < 100)
        for changes, label in ((dict(status="cancelled"), "Đã hủy"),
                               (dict(starts_at="2026-11-01T08:00"), "Đã khởi hành"),
                               (dict(status="closed"), "Đóng bán"), (dict(tour_active=False), "Đóng bán")):
            state = departure_state(dict(row, remaining=1, **changes), self.service.now())
            self.assertEqual(state["operational_label"], label)
            self.assertFalse(state["capacity_warning"])
            self.assertFalse(state["bookable"])

    def test_booking_pending_reduction_cancellation_and_capacity_changes(self):
        self.service.update_capacity("D1", 10)
        people = [dict(name=f"Khách {i}", birth_date="1990-01-01") for i in range(8)]
        self.service.book("B1", "D1", self.contact, people)
        self.assertEqual(self.service.search()[0]["capacity_label"], "Sắp đầy")
        self.service.request_reduction("B1", [0], "Bớt khách", 1)
        self.assertEqual(self.service.search()[0]["capacity_label"], "Sắp đầy")
        self.service.resolve_reduction("B1", True, "Xác nhận", 2)
        self.assertEqual(self.service.search()[0]["capacity_label"], "Bình thường")
        self.service.update_capacity("D1", 7, reason="Giảm xe")
        self.assertEqual(self.service.search()[0]["capacity_label"], "Hết chỗ")
        self.service.request_cancel("B1", "Bận", 3)
        self.assertEqual(self.service.search()[0]["capacity_label"], "Hết chỗ")
        self.service.resolve_cancel("B1", True, "Duyệt hủy", 4)
        row = self.service.search()[0]
        self.assertEqual((row["remaining"], row["capacity_label"]), (7, "Bình thường"))
        before = self.store.read()
        month_row = self.service.departure_month(2027, 1)["days"]["2027-01-01"][0]
        self.assertEqual(month_row["calendar_status"], row["operational_label"])
        self.assertEqual(before, self.store.read())


class CapacityGuiTests(unittest.TestCase):
    setUp = views.AdvancedViewTests.setUp

    def test_warning_appears_in_dashboard_departure_and_calendar_for_user(self):
        code = self.service.available_departures()[0]["code"]
        self.service.update_capacity(code, 10, reason="Đổi xe")
        self.service.book("WARNING", code, dict(name="Liên hệ", phone="0901234567", email="demo@example.org"),
                          [dict(name=f"Khách {i}", birth_date="1990-01-01") for i in range(9)])
        self.session.create_user("Staff", "private-test-123")
        self.session.login("Staff", "private-test-123")
        self.app.home()
        self.root.geometry("940x600")
        self.app.show("Tổng quan")
        self.root.update()
        buttons = [w for w in children(self.app.content)
                   if w.winfo_class() == "TButton" and w.cget("text") == f"Xem cảnh báo {code}"]
        self.assertEqual(len(buttons), 1)
        buttons[0].invoke()
        self.root.update()
        self.assertEqual(self.app.page.selected_code, code)
        labels = [w.cget("text") for w in children(self.app.page.detail_panel) if w.winfo_class() == "TLabel"]
        self.assertIn("Gần hết chỗ", labels)
        calendar = self.app.page.departure_calendar()
        start = datetime.fromisoformat(self.service.search()[0]["starts_at"])
        calendar.year, calendar.month = start.year, start.month
        calendar.refresh()
        key = start.date().isoformat()
        calendar.select_day(key)
        self.root.update()
        self.assertIn("!", calendar.day_buttons[key].cget("text"))
        self.assertEqual(calendar.table.tree.set(code, "status"), "Gần hết chỗ")
        calendar.table.tree.selection_set(code)
        calendar.update_actions()
        self.assertFalse(calendar.book_button.instate(["disabled"]))
