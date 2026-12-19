"""Regression checks for contact drafts, cancellation history and report filters."""
from copy import deepcopy
from datetime import datetime
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from gui.booking_wizard import BookingWizard
from gui.bookings import BookingView, CancellationView, latest_decision
from gui.reports import ReportView
from storage import StorageError
from tests import test_service as baseline
from tests.tk_workspace import create_window


def buttons(widget, label):
    return [child for child in widget.winfo_children()
            if child.winfo_class() == "TButton" and child.cget("text") == label] + [
                button for child in widget.winfo_children() for button in buttons(child, label)]


def texts(widget):
    own = [str(widget.cget("text"))] if "text" in widget.keys() else []
    return own + [text for child in widget.winfo_children() for text in texts(child)]


class Phase27ViewTests(unittest.TestCase):
    def setUp(self):
        baseline.ServiceTests.setUp(self)
        self.service.update_capacity("D1", 10)
        self.root = create_window()
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.app = SimpleNamespace(root=self.root, service=self.service, session=self.session,
                                   toast=lambda message: None, guard=lambda action: action(),
                                   show_booking=lambda: None)

    def wizard(self):
        wizard = BookingWizard(self.root, self.app, "D1")
        for key, value in self.contact.items():
            wizard.entries[key].insert(0, value)
        wizard.contact_birth.insert(0, "1990-01-01")
        return wizard

    def profile(self, wizard):
        self.service.book("PROFILE", "D1", dict(name="B", phone="0901234567", email="b@test.vn"),
                          [dict(name="B", birth_date="1990-01-01")], save_profile=True)
        wizard.search_customers()
        wizard.customer_picker.current(0)
        wizard.choose_customer()

    def page(self, kind):
        page = kind(self.root, self.app)
        self.app.page = page
        self.app.refresh = page.refresh
        page.select_booking("B1")
        return page

    def test_infant_label_and_adult_representative(self):
        wizard = self.wizard()
        wizard.passengers[:] = [dict(name="Bé", birth_date="2026-11-01"),
                                dict(name="Anh", birth_date="2009-01-01")]
        wizard.refresh_people()
        labels = texts(wizard.guest_rows)
        self.assertIn("2026-11-01 · Dưới 1 tuổi", labels)
        self.assertEqual(labels.count("Đại diện đoàn"), 1)
        wizard.set_representative(1, True)
        with self.assertRaisesRegex(ValueError, "đủ 18 tuổi"):
            wizard.set_representative(0, True)
        self.assertTrue(wizard.passengers[1]["representative"])
        self.assertFalse(wizard.passengers[0].get("representative"))
        wizard.next()
        self.assertEqual(wizard.displayed["passengers"][0]["age"], 0)
        self.assertEqual(wizard.displayed["passengers"][0]["price"], 50)

    def test_switch_profile_removes_auto_contact_and_keeps_four_manual_people(self):
        wizard = self.wizard()
        manual = [dict(name=f"Manual {i}", birth_date="1990-01-01") for i in range(4)]
        wizard.passengers[:] = deepcopy(manual)
        wizard.contact_travels.set(True)
        wizard.update_contact_passenger()
        wizard.set_representative(4, True)
        self.profile(wizard)
        self.assertEqual(wizard.passengers, manual)
        wizard.next()
        self.assertEqual(wizard.step, 1, wizard.error.cget("text"))
        self.assertEqual(len(wizard.displayed["passengers"]), 4)
        self.assertEqual(wizard.displayed["total"], 400)
        wizard.back()
        self.assertEqual(len(wizard.passengers), 4)
        wizard.next()
        wizard.next()
        saved = self.store.read()["bookings"][wizard.entries["code"].get()]
        self.assertEqual(len(saved["passengers"]), 4)
        self.assertEqual(saved["total"], 400)

    def test_new_customer_removes_auto_contact(self):
        wizard = self.wizard()
        wizard.contact_travels.set(True)
        wizard.update_contact_passenger()
        wizard.new_customer()
        self.assertEqual(wizard.passengers, [])
        self.assertIn("0 khách", wizard.people_subtotal.cget("text"))

    def test_manual_contact_is_preserved_when_switching_or_unchecking(self):
        wizard = self.wizard()
        manual = dict(name=self.contact["name"], birth_date="1990-01-01", representative=True)
        wizard.passengers[:] = [deepcopy(manual)]
        wizard.contact_travels.set(True)
        wizard.update_contact_passenger()
        self.assertFalse(wizard.contact_added_passenger)
        wizard.contact_travels.set(False)
        wizard.update_contact_passenger()
        self.assertEqual(wizard.passengers, [manual])
        self.profile(wizard)
        self.assertEqual(wizard.passengers, [manual])

    def test_edit_contact_keeps_manual_identity_and_deduplicates_auto_person(self):
        wizard = self.wizard()
        manual = dict(name=self.contact["name"], birth_date="1990-01-01")
        wizard.passengers[:] = [deepcopy(manual), dict(name="B", birth_date="1990-01-01")]
        wizard.contact_travels.set(True)
        wizard.update_contact_passenger()
        wizard.entries["name"].delete(0, "end")
        wizard.entries["name"].insert(0, "C")
        wizard.update_contact_passenger()
        self.assertEqual(wizard.passengers[0], manual)
        self.assertEqual(len(wizard.passengers), 3)
        wizard.entries["name"].delete(0, "end")
        wizard.entries["name"].insert(0, "b")
        wizard.update_contact_passenger()
        self.assertEqual([p["name"] for p in wizard.passengers], [manual["name"], "B"])
        self.assertFalse(wizard.contact_added_passenger)
        wizard.contact_travels.set(False)
        wizard.update_contact_passenger()
        self.assertEqual(len(wizard.passengers), 2)

    def test_expiry_is_latest_when_events_share_timestamp(self):
        record = dict(history=[dict(action="cancel_rejected", at="2027-01-01T08:00"),
                               dict(action="cancel_requested", at="2027-01-01T08:00"),
                               dict(action="cancel_expired", at="2027-01-01T08:00")])
        self.assertEqual(latest_decision(record)["action"], "cancel_expired")

    def test_noncanonical_month_matches_canonical_month(self):
        self.assertEqual(self.service.statistics(month="2027-1"), self.service.statistics(month="2027-01"))
        self.assertEqual(len(self.service.statistics(month="2027-1")), 1)

    def test_direct_or_departure_cancellation_closes_only_an_actual_request(self):
        for action in ("direct_cancelled", "departure_cancelled"):
            with self.subTest(action=action):
                event = dict(action=action, request="Yêu cầu mới")
                old = dict(action="cancel_rejected", request="Yêu cầu trước")
                self.assertIs(latest_decision(dict(history=[old, event])), event)
                self.assertIsNone(latest_decision(dict(history=[dict(action=action, request=None)])))

    def test_expired_latest_request_appears_only_in_processed_queue(self):
        record = self.service.book("B1", "D1", self.contact, self.people)
        version = record["version"]
        self.service.request_cancel("B1", "Yêu cầu đầu", expected_version=version)
        self.service.resolve_cancel("B1", False, "Xác nhận lại", expected_version=version + 1)
        self.service.request_cancel("B1", "Yêu cầu mới", expected_version=version + 2)
        before = self.service.statistics()
        self.service.now = lambda: datetime(2027, 1, 1, 8)
        page = CancellationView(self.root, self.app)
        self.app.page = page
        self.app.refresh = page.refresh
        self.assertNotIn("B1", page.records)
        page.status_filter.set("Đã xử lý")
        page.refresh()
        page.select_booking("B1")
        record = page.records["B1"]
        self.assertEqual(latest_decision(record)["request"], "Yêu cầu mới")
        self.assertEqual(record["status"], "confirmed")
        self.assertEqual(self.service.statistics(), before)
        self.assertEqual([h["action"] for h in record["history"]].count("cancel_rejected"), 1)
        self.assertIn("Hết hạn", texts(page.detail_panel))

    def test_report_storage_error_is_shown_as_data_error(self):
        page = ReportView(self.root, self.app)
        with patch.object(self.service, "statistics", side_effect=StorageError("Sai tổng đơn B1")):
            self.assertFalse(page.apply_period())
        self.assertIn("Sai tổng đơn B1", page.period_error.cget("text"))
        self.assertNotIn("Nhập tháng", page.period_error.cget("text"))

    def test_reduction_back_keeps_selection_and_submit_once(self):
        self.service.book("B1", "D1", self.contact, [dict(name=n, birth_date="1990-01-01") for n in "ABCDE"])
        page = self.page(BookingView)
        record = page.records["B1"]
        panel = page.reduce(record)
        panel.choices[1].invoke()
        panel.choices[3].invoke()
        panel.next_button.invoke()
        reason = page.draft
        buttons(reason, "Quay lại")[0].invoke()
        restored = page.draft
        self.assertIsNotNone(restored)
        self.assertEqual([i for i, choice in enumerate(restored.choices) if choice.get()], [1, 3])
        restored.next_button.invoke()
        form = page.draft
        form.reason.insert(0, "Hai khách không tham gia")
        with patch.object(self.service, "request_reduction", wraps=self.service.request_reduction) as request:
            form.save_button.invoke()
        self.assertEqual(request.call_count, 1)
        saved = self.service.list_bookings()[0]
        self.assertEqual(saved["reduction_request"]["amounts"]["remaining"], 3)

    def test_reduction_back_discards_stale_selection(self):
        self.service.book("B1", "D1", self.contact, [dict(name=n, birth_date="1990-01-01") for n in "ABC"])
        page = self.page(BookingView)
        panel = page.reduce(page.records["B1"])
        panel.choices[1].invoke()
        panel.next_button.invoke()
        reason = page.draft
        self.service.amend_booking("B1", add_passengers=[dict(name="D", birth_date="1990-01-01")],
                                   expected_version=page.records["B1"]["version"])
        buttons(reason, "Quay lại")[0].invoke()
        self.assertIsNone(page.draft)
        self.assertFalse(panel.winfo_exists())
        self.assertEqual(len(page.records["B1"]["passengers"]), 4)

    def test_reduction_submit_ignores_reentrant_confirmation(self):
        self.service.book("B1", "D1", self.contact, self.people)
        page = self.page(BookingView)
        panel = page.reduce(page.records["B1"])
        panel.choices[0].invoke()
        panel.next_button.invoke()
        form = page.draft
        form.reason.insert(0, "Khách bận")
        request = self.service.request_reduction
        def submit(*args, **kwargs):
            form.save_button.invoke()
            return request(*args, **kwargs)
        with patch.object(self.service, "request_reduction", side_effect=submit) as called:
            form.save_button.invoke()
        self.assertEqual(called.call_count, 1)

    def test_mixed_amendment_shows_error_before_service(self):
        self.service.book("B1", "D1", self.contact, self.people)
        page = self.page(BookingView)
        panel = page.amend()
        panel.passengers.append(dict(name="C", birth_date="1990-01-01"))
        panel.remove_people[0].invoke()
        with patch.object(self.service, "amend_booking") as amend:
            panel.save_button.invoke()
        amend.assert_not_called()
        self.assertIn("từng thao tác riêng", panel.error.cget("text"))

