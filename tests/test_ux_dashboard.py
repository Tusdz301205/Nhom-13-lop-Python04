"""Lối tắt Tổng quan nhận đúng đợt, đúng loại yêu cầu, đúng vai trò."""
import unittest
from tkinter import ttk
from tests import test_stage3_gui as fixtures
from tests.test_task_navigation import descendants


class DashboardTests(unittest.TestCase):
    setUp = fixtures.AdvancedViewTests.setUp

    def click(self, title):
        self.root.update()
        button = next(child for child in descendants(self.app.content)
                      if isinstance(child, ttk.Button) and child.cget("text") == title)
        button.invoke()
        self.root.update()

    def test_open_reduction_for_admin_and_staff(self):
        code = self.service.available_departures(2)[0]["code"]
        self.service.book("REQ1", code, dict(name="Liên hệ", phone="0901234567", email="demo@example.org"),
                          [dict(name=name, birth_date="1990-01-01") for name in ("An", "Bình")])
        self.service.request_reduction("REQ1", [0], "Bận việc", 1)
        self.session.create_user("Staff", "temporary-demo")
        before = self.service.store.read()
        for staff in (False, True):
            if staff:
                self.session.login("Staff", "temporary-demo")
            self.app.home()
            self.click("Theo dõi giảm" if staff else "Xử lý giảm")
            self.assertEqual(self.app.page.selected_code, "REQ1")
            self.assertEqual(self.app.page.status_filter.get(), "Giảm khách")
            can_approve = any(isinstance(w, ttk.Button) and w.cget("text") == "Duyệt giảm"
                              for w in descendants(self.app.page))
            self.assertEqual(can_approve, not staff)
            self.assertEqual(self.service.store.read(), before)

    def test_direct_booking_uses_advertised_departure(self):
        first = self.service.available_departures()[0]["code"]
        self.click("Nhận khách")
        self.assertEqual(self.app.page.departure_code, first)
        self.assertTrue(self.app.page.trip_strip.winfo_ismapped())
        self.assertEqual(self.service.list_bookings(), [])

    def test_return_from_trip_reopens_same_tour_and_tab(self):
        self.root.geometry("940x600")
        page = self.app.show("Quản lý Tour")
        self.root.update()
        row = self.service.available_departures()[0]
        page.query.search_variable.set(row["destination"])
        page.select_tour(row["tour_code"])
        page.sections.select(3)
        self.root.update()
        page.open_departure(row["code"])
        self.root.update()
        self.assertEqual(self.app.page.selected_code, row["code"])
        self.app.go_back()
        self.root.update()
        returned = self.app.page
        self.assertEqual(returned.query.get(), row["destination"])
        self.assertEqual(returned.selected_code, row["tour_code"])
        self.assertEqual(returned.sections.index(returned.sections.select()), 3)
        self.assertTrue(returned.detail.winfo_ismapped())
