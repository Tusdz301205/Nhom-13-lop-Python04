"""Giữ dấu vết xử lý và xác nhận đúng đối tượng trước khi thay đổi đơn."""
from copy import deepcopy
from datetime import datetime
import unittest
from unittest.mock import patch

from gui.bookings import BookingView, CancellationView, latest_reduction_decision
from tests import test_phase27_views as fixtures


class OrderExperienceTests(unittest.TestCase):
    setUp = fixtures.Phase27ViewTests.setUp
    page = fixtures.Phase27ViewTests.page

    def book(self):
        return self.service.book("B1", "D1", self.contact, self.people, ["S1", "S2"])

    def test_program_uses_frozen_snapshot_and_back_keeps_scope_tab(self):
        self.book()
        tour = deepcopy(self.tour)
        tour["itinerary"][0]["activities"][0]["place"] = "MẪU ĐÃ ĐỔI"
        self.service.save_tour(**tour)
        page = self.page(BookingView)
        page.query.insert(0, "B1")
        page.select_departure("D1")
        page.select_booking("B1")
        page.tabs.select(3)
        content = fixtures.texts(page.tabs.winfo_children()[3])
        self.assertTrue(any("Huế" in text for text in content))
        self.assertFalse(any("MẪU ĐÃ ĐỔI" in text for text in content))
        state = page.navigation_state()
        page.destroy()
        restored = self.page(BookingView)
        restored.restore_navigation(state)
        self.assertEqual(restored.navigation_state(), state)

    def test_pending_and_approved_reduction_are_visible_in_distinct_lists(self):
        self.book()
        self.service.request_reduction("B1", [1], "Một khách bận", 1)
        page = self.page(BookingView)
        page.status_filter.set("Chờ giảm")
        page.refresh()
        self.assertIn("B1", page.records)
        self.assertIn("Chờ duyệt giảm", " ".join(fixtures.texts(page.detail_panel)))
        self.service.resolve_reduction("B1", True, "Đã xác minh", 2)
        page.destroy()
        queue = self.page(CancellationView)
        queue.status_filter.set("Giảm khách")
        queue.refresh()
        self.assertNotIn("B1", queue.records)
        queue.status_filter.set("Giảm đã xử lý")
        queue.refresh()
        queue.select_booking("B1")
        self.assertIn("B1", queue.records)
        self.assertIn("Đã duyệt giảm", fixtures.texts(queue.detail_panel))
        self.assertTrue(any("Sau xử lý" in text for text in fixtures.texts(queue.detail_panel)))
        queue.status_filter.set("Đã xử lý")
        queue.refresh()
        self.assertNotIn("B1", queue.records)

    def test_rejected_and_expired_reduction_are_retrievable(self):
        self.book()
        self.service.request_reduction("B1", [1], "Một khách bận", 1)
        self.service.resolve_reduction("B1", False, "Khách xác nhận đi", 2)
        queue = self.page(CancellationView)
        queue.status_filter.set("Giảm đã xử lý")
        queue.refresh()
        queue.select_booking("B1")
        self.assertIn("Đã từ chối giảm", fixtures.texts(queue.detail_panel))
        current = self.service.list_bookings()[0]
        self.service.request_reduction("B1", [1], "Yêu cầu mới", current["version"])
        self.service.now = lambda: datetime(2027, 1, 2)
        queue.refresh()
        queue.select_booking("B1")
        self.assertEqual(latest_reduction_decision(queue.records["B1"])["action"], "reduction_invalidated")
        self.assertIn("Yêu cầu giảm hết hiệu lực", fixtures.texts(queue.detail_panel))

    def test_confirmation_names_order_and_impact_and_decline_keeps_request(self):
        self.book()
        self.service.request_reduction("B1", [1], "Một khách bận", 1)
        page = self.page(CancellationView)
        page.status_filter.set("Giảm khách")
        page.refresh()
        page.select_booking("B1")
        before = self.store.read()
        panel = page.resolve_reduction(page.records["B1"], True)
        panel.reason.insert(0, "Đã kiểm tra")
        with patch("gui.bookings.messagebox.askyesno", return_value=False) as ask:
            panel.save_button.invoke()
            prompt = ask.call_args.args[1]
            for expected in ("B1", "B", "1 chỗ", "Trước", "Sau", "hoàn lại"):
                self.assertIn(expected, prompt)
        self.assertEqual(self.store.read(), before)
        self.assertEqual(panel.reason.get(), "Đã kiểm tra")

    def test_reduction_retry_keeps_specific_submit_name(self):
        self.book()
        page = self.page(BookingView)
        panel = page.reduce(page.records["B1"])
        panel.choices[1].invoke()
        panel.next_button.invoke()
        reason = page.draft
        before = self.store.read()
        reason.save_button.invoke()
        self.assertEqual(reason.save_button.cget("text"), "Gửi yêu cầu giảm")
        self.assertEqual(self.store.read(), before)
        self.assertIsNone(self.service.list_bookings()[0].get("reduction_request"))

    def test_amend_requires_birth_and_declining_reduction_keeps_draft(self):
        self.book()
        page = self.page(BookingView)
        panel = page.amend()
        panel.person_name.insert(0, "Khách mới")
        panel.add_button.invoke()
        self.assertEqual(panel.passengers, [])
        self.assertIn("ngày sinh", panel.error.cget("text"))
        panel.person_name.delete(0, "end")
        panel.remove_people[1].invoke()
        panel.remove_services["S2"].invoke()
        panel.reason.insert(0, "Khách đề nghị")
        before = self.store.read()
        with patch("gui.bookings.messagebox.askyesno", return_value=False) as ask:
            panel.save_button.invoke()
            self.assertIn("B1", ask.call_args.args[1])
            self.assertIn("B", ask.call_args.args[1])
            self.assertIn("Trước · 2 khách · 190", ask.call_args.args[1])
            self.assertIn("Sau · 1 khách · 110", ask.call_args.args[1])
            self.assertIn("Dịch vụ bỏ · Xe", ask.call_args.args[1])
        self.assertIs(page.draft, panel)
        self.assertEqual(self.store.read(), before)
