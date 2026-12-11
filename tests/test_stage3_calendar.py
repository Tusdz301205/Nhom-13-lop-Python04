"""Lịch tháng và đường mở đúng đợt trên Tk bằng dữ liệu tạm."""
from datetime import datetime
import unittest
from unittest.mock import patch

from tests import test_service as baseline
from tests import test_stage3_gui as views
from gui.app import BOOKING


class DepartureMonthTests(unittest.TestCase):
    setUp = baseline.ServiceTests.setUp

    def test_month_lengths_and_empty_days_without_writes(self):
        before = self.store.read()
        for year, month, count in ((2027, 2, 28), (2028, 2, 29), (2027, 4, 30), (2027, 1, 31)):
            with self.subTest(year=year, month=month):
                result = self.service.departure_month(year, month)
                self.assertEqual(sum(day > 0 for week in result["weeks"] for day in week), count)
                self.assertEqual(bool(result["days"]), month == 1)
        self.assertEqual(self.store.read(), before)
        for year, month in ((0, 1), (2027, 13), (True, 1), (2027, 0)):
            with self.subTest(year=year, month=month), self.assertRaises(ValueError):
                self.service.departure_month(year, month)

    def test_same_day_full_cancelled_and_departed_states(self):
        self.service.book("B", "D1", self.contact, self.people)
        self.service.create_departure("D2", "T1", "2027-01-01T09:00", 2)
        self.service.cancel_departure("D2", "Hủy đợt mẫu")
        rows = self.service.departure_month(2027, 1)["days"]["2027-01-01"]
        self.assertEqual([row["code"] for row in rows], ["D1", "D2"])
        self.assertEqual([row["calendar_status"] for row in rows], ["Hết chỗ", "Đã hủy"])
        self.service.now = lambda: datetime(2027, 1, 1, 8)
        rows = self.service.departure_month(2027, 1)["days"]["2027-01-01"]
        self.assertEqual([row["calendar_status"] for row in rows], ["Đã khởi hành", "Đã hủy"])

    def test_read_permission(self):
        self.session.role = "User"
        self.assertTrue(self.service.departure_month(2027, 1)["days"])
        self.session.role = None
        with self.assertRaises(PermissionError):
            self.service.departure_month(2027, 1)


class DepartureMonthGuiTests(unittest.TestCase):
    setUp = views.AdvancedViewTests.setUp

    def calendar(self):
        view = self.app.show("Đợt khởi hành")
        dialog = view.departure_calendar()
        row = self.service.search()[0]
        when = datetime.fromisoformat(row["starts_at"])
        dialog.year, dialog.month = when.year, when.month
        dialog.refresh()
        dialog.select_day(when.date().isoformat())
        return view, dialog, row["code"]

    def test_user_calendar_small_window_month_navigation_and_open_detail(self):
        self.session.create_user("Staff", "private-test-123")
        self.session.login("Staff", "private-test-123")
        self.app.home()
        self.root.geometry("940x600")
        view, dialog, code = self.calendar()
        self.root.update()
        self.assertLessEqual(dialog.winfo_width(), self.root.winfo_width())
        self.assertLessEqual(dialog.winfo_height(), self.root.winfo_height())
        dialog.year, dialog.month = 2027, 12
        dialog.change_month(1)
        self.assertEqual((dialog.year, dialog.month), (2028, 1))
        dialog.change_month(-1)
        self.assertEqual((dialog.year, dialog.month), (2027, 12))
        dialog.current_month()
        self.assertEqual((dialog.year, dialog.month), (self.service.now().year, self.service.now().month))
        when = datetime.fromisoformat(self.service.search()[0]["starts_at"])
        dialog.year, dialog.month = when.year, when.month
        dialog.refresh()
        dialog.select_day(when.date().isoformat())
        dialog.table.tree.selection_set(code)
        dialog.update_actions()
        self.assertFalse(dialog.save_button.instate(["disabled"]))
        dialog.save_button.invoke()
        self.root.update()
        self.assertEqual(view.selected_code, code)

    def test_booking_rechecks_live_availability(self):
        view, dialog, code = self.calendar()
        dialog.table.tree.selection_set(code)
        dialog.update_actions()
        self.assertFalse(dialog.book_button.instate(["disabled"]))
        self.service.set_departure_open(code, False)
        with self.assertRaisesRegex(ValueError, "thay đổi"):
            dialog.book()
        self.assertTrue(dialog.book_button.instate(["disabled"]))
        dialog.destroy()
        self.service.set_departure_open(code, True)
        dialog = view.departure_calendar()
        when = datetime.fromisoformat(self.service.search()[0]["starts_at"])
        dialog.year, dialog.month = when.year, when.month
        dialog.refresh()
        dialog.select_day(when.date().isoformat())
        dialog.table.tree.selection_set(code)
        dialog.book()
        self.assertEqual(self.app.current, BOOKING)
        self.assertEqual(self.app.page.departure_code, code)

    def test_selection_uses_loaded_rows_and_declining_draft_keeps_calendar(self):
        view, dialog, code = self.calendar()
        dialog.table.tree.selection_set(code)
        with patch.object(self.service, "available_departures", side_effect=AssertionError("Không đọc lại trong callback chọn dòng")):
            dialog.update_actions()
        with patch.object(view, "can_leave", return_value=False):
            dialog.open_detail()
        self.assertTrue(dialog.winfo_exists())
        self.assertIs(self.app.page, view)
