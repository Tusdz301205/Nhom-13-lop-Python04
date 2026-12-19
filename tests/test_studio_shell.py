"""Điều hướng tìm nhanh dùng đúng quyền và kiểm tra nháp như thanh bên."""

import unittest
from unittest.mock import patch

from tests import test_stage3_gui as fixtures


class FinderTests(unittest.TestCase):
    setUp = fixtures.AdvancedViewTests.setUp

    def search(self, query):
        self.root.update()
        self.app.quick_button.invoke()
        finder = self.app.finder
        self.root.update()
        finder.query.set(query)
        self.root.update()
        return finder

    def test_unaccented_tour_and_exact_trip_code_open_the_correct_record(self):
        initial = self.service.store.read()
        finder = self.search("kham pha hue")
        self.assertEqual({item.kind for item in finder.matches}, {"Tour", "Chuyến"})
        finder.choose(next(i for i, item in enumerate(finder.matches) if item.kind == "Tour"))
        finder.activate()
        self.root.update()
        self.assertEqual(self.app.page.selected_code, "T-HUE")
        trip = self.service.available_departures()[0]
        finder = self.search(trip["code"].lower())
        self.assertEqual(finder.matches[0].code, trip["code"])
        finder.activate()
        self.root.update()
        self.assertEqual(self.app.page.selected_code, trip["code"])
        self.assertEqual(self.service.store.read(), initial)

    def test_phone_search_and_no_match_do_not_modify_booking(self):
        trip = self.service.available_departures()[0]
        self.service.book("ORD123", trip["code"], dict(name="Đỗ An", phone="0901234567", email="demo@example.org"),
                          [dict(name="An", birth_date="1990-01-01")])
        initial = self.service.store.read()
        finder = self.search("zzunknown")
        self.assertTrue(finder.open_button.instate(["disabled"]))
        finder.activate()
        self.assertTrue(finder.winfo_exists())
        for term in ("do an", "0901234567"):
            finder.query.set(term)
            self.assertEqual([result.code for result in finder.matches], ["ORD123"])
        finder.activate()
        self.root.update()
        self.assertEqual(self.app.page.selected_code, "ORD123")
        self.assertEqual(self.app.viewport.yview()[0], 0)
        self.assertEqual(self.service.store.read(), initial)

    def test_staff_results_and_draft_guard(self):
        self.session.create_user("NhanVien", "private-test-123")
        self.session.login("NhanVien", "private-test-123")
        self.app.home()
        finder = self.search("")
        self.assertEqual({item.route for item in finder.matches}, set(self.app.locations))
        finder.query.set("thong ke")
        self.assertEqual(finder.matches, [])
        finder.dismiss()
        page = self.app.show("Tài khoản")
        with patch.object(page, "can_leave", return_value=False) as leave:
            self.search("T-HUE").activate()
            leave.assert_called_once()
        self.assertIs(page, self.app.page)
        self.assertIsNone(self.root.grab_current())
        self.app.logout()
        self.assertFalse(self.root.bind("<Control-k>"))
        self.assertIsNone(self.app.finder)
