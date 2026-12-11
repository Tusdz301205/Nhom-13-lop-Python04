"""Kiểm tra wizard bằng Tk thật và kho riêng cho mỗi tình huống."""
import tempfile
import tkinter as tk
import unittest
from tests.tk_workspace import create_window
from pathlib import Path
from types import SimpleNamespace

from auth import Session
from demo import load_demo
from service import TourService
from storage import JsonStore
from gui.booking_wizard import BookingWizard


class BookingWizardTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.directory = Path(self.temp.name)
        load_demo(self.directory)
        self.session = Session(self.directory / "accounts.json")
        self.session.setup_admin("Test", "password123")
        self.session.login("Test", "password123")
        self.service = TourService(JsonStore(self.directory / "tours.json"), self.session)
        try:
            self.root = create_window()
        except tk.TclError:
            self.temp.cleanup()
            self.skipTest("Cần Tk có màn hình để chạy kiểm thử tương tác.")
        self.root.withdraw()
        self.app = SimpleNamespace(root=self.root, service=self.service, session=self.session)
        self.wizard = BookingWizard(self.root, self.app, "HUE01")
        self.wizard.pack()
        self.root.update()


    def tearDown(self):
        if hasattr(self, "root"):
            self.root.destroy()
            self.root.update_idletasks()
        self.temp.cleanup()

    def complete_people(self):
        for key, value in dict(name="Nguyen Van A", email="a@test.vn", phone="0901234567").items():
            self.wizard.entries[key].delete(0, "end")
            self.wizard.entries[key].insert(0, value)
        self.wizard.passengers.append(dict(name="Nguyen Van A", birth_date="1990-01-01"))

    def test_saved_family_and_contact_are_not_duplicated(self):
        contact = dict(name="An", email="an@example.org", phone="0901234567")
        people = [dict(name=name, birth_date="1990-01-01") for name in ("An", "Bình", "Chi")]
        original = self.service.book("OLD", "HUE01", contact, people, save_profile=True)
        w = self.wizard
        w.customer_query.insert(0, "090123")
        w.search_customers()
        w.customer_picker.current(0)
        w.choose_customer()
        self.assertEqual(w.entries["email"].get(), contact["email"])
        for choice in w.saved_passenger_choices.values():
            choice.invoke()
        w.add_saved_passenger()
        w.contact_travels.set(True)
        w.next()
        self.assertEqual(w.step, 0)
        self.assertIn("ngày sinh", w.error.cget("text"))
        w.contact_birth.insert(0, "1990-01-01")
        w.update_contact_passenger()
        w.update_contact_passenger()
        self.assertEqual(len(w.passengers), 3)
        w.next()
        self.assertEqual(w.step, 1)
        self.assertEqual(self.service.list_bookings(), [original])
        w.next()
        self.assertTrue(w.saved, w.error.cget("text"))
        self.assertEqual(self.service.list_bookings()[0], original)
        self.assertEqual(len(self.service.list_bookings()[1]["passengers"]), 3)

    def review(self):
        self.complete_people()
        self.wizard.next()

        self.assertEqual(self.wizard.step, 1)

    def test_back_preserves_draft_and_final_submit_is_once(self):
        self.complete_people()
        self.wizard.next()
        self.wizard.back()
        self.assertEqual(self.wizard.entries["name"].get(), "Nguyen Van A")
        self.assertEqual(len(self.wizard.passengers), 1)
        self.assertEqual(self.service.list_bookings(), [])
        self.wizard.next()

        self.assertEqual(self.service.list_bookings(), [])
        self.wizard.next()
        self.wizard.next()
        self.assertEqual(len(self.service.list_bookings()), 1)
        self.assertTrue(self.wizard.saved)
        self.assertEqual(self.wizard.review_badge.cget("text"), "Đã đăng ký")
        persisted = JsonStore(self.directory / "tours.json").read()
        self.assertEqual(len(persisted["bookings"]), 1)

    def test_updated_program_requires_review_without_losing_pending_booking(self):
        self.review()
        w = self.wizard
        original_total = w.displayed["total"]
        tour = next(t for t in self.service.list_tours() if t["code"] == "T-HUE")
        tour["name"] = "Tên chương trình cập nhật"
        tour["itinerary"][0]["activities"][0]["description"] = "Nội dung kiểm thử mới"
        self.service.save_tour(**tour)
        w.next()
        self.assertEqual(w.step, 1)
        self.assertFalse(w.saved)
        self.assertEqual(self.service.list_bookings(), [])
        self.assertEqual(w.entries["name"].get(), "Nguyen Van A")
        self.assertEqual(len(w.passengers), 1)
        self.assertEqual(w.displayed["total"], original_total)
        self.assertIn(tour["name"], w.review.cget("text"))
        self.assertIn("Nội dung kiểm thử mới", w.review_program.cget("text"))
        self.assertTrue(w.review_program.winfo_manager())
        w.next()
        self.assertEqual(len(self.service.list_bookings()), 1)


    def test_unavailable_requested_trip_requires_a_new_selection(self):
        wizard = BookingWizard(self.root, self.app, "UNAVAILABLE")
        wizard.next()
        self.assertEqual(wizard.step, 0)
        self.assertEqual(wizard.trip_value.get(), "")
        self.assertEqual(self.service.list_bookings(), [])
        wizard.trip_value.set("HUE01")
        wizard.choose()
        self.assertEqual(str(wizard.save_button.cget("state")), "normal")
        self.assertEqual(wizard.step, 0)
        self.assertEqual(wizard.departure_code, "HUE01")
        wizard.destroy()

    def test_passenger_edit_reprices_and_cancel_keeps_original(self):
        self.complete_people()
        self.wizard.refresh_people()
        self.wizard.edit_person(0)
        self.wizard.person_name.delete(0, "end")
        self.wizard.person_name.insert(0, "Nguyen Van B")
        self.wizard.person_birth.set_date("2020-01-01")
        self.wizard.add_person()
        self.assertEqual(len(self.wizard.passengers), 1)
        self.assertEqual(self.wizard.passengers[0]["name"], "Nguyen Van B")
        self.assertEqual(self.wizard.quote()["ticket_total"], 450000)
        self.wizard.edit_person(0)
        self.wizard.person_name.delete(0, "end")
        self.wizard.person_name.insert(0, "Unsaved")
        self.wizard.cancel_person_edit()
        self.assertEqual(self.wizard.passengers[0]["name"], "Nguyen Van B")
        self.assertEqual(self.service.list_bookings(), [])

    def test_failed_save_releases_processing_guard_and_keeps_draft(self):
        from unittest.mock import patch
        self.review()
        with patch.object(self.service, "book", side_effect=OSError("Lỗi ghi thử")):
            self.wizard.next()
        self.assertFalse(self.wizard.processing)
        self.assertFalse(self.wizard.saved)
        self.assertIn("Lỗi ghi thử", self.wizard.error.cget("text"))
        self.assertEqual(len(self.wizard.passengers), 1)
        self.assertEqual(str(self.wizard.save_button.cget("state")), "normal")
        self.wizard.next()
        self.assertTrue(self.wizard.saved)

    def test_departure_capacity_draft_and_occupied_seat_check(self):
        from unittest.mock import patch
        from tkinter import messagebox
        from gui.departures import DepartureView
        self.wizard.destroy()
        self.service.book("OCCUPIED", "HUE01",
                          dict(name="Test", email="test@test.vn", phone="0901234567"),
                          [dict(name="One", birth_date="1990-01-01"),
                           dict(name="Two", birth_date="1991-01-01")])
        original = next(d for d in self.service.search() if d["code"] == "HUE01")
        self.service.create_departure("SECOND", "T-HUE", original["starts_at"], 20)
        page = DepartureView(self.root, self.app)
        page.open_departure("HUE01")
        draft = page.capacity()
        draft.entries["capacity"].delete(0, "end")
        draft.entries["capacity"].insert(0, "1")
        with patch.object(messagebox, "askyesno", return_value=False):
            page.open_departure("SECOND")
        self.assertEqual(page.selected_code, "HUE01")
        self.assertIs(page.draft, draft)
        draft.save_button.invoke()
        self.assertEqual(next(d for d in self.service.search() if d["code"] == "HUE01")["capacity"], 12)
        self.assertIs(page.draft, draft)
        draft.entries["capacity"].delete(0, "end")
        draft.entries["capacity"].insert(0, "15")
        draft.save_button.invoke()
        self.assertIsNone(page.draft)
        self.assertEqual(next(d for d in self.service.search() if d["code"] == "HUE01")["capacity"], 15)
        page.destroy()

    def test_cancellation_confirm_retains_draft_and_processed_history(self):
        from unittest.mock import patch
        from tkinter import messagebox
        from gui.bookings import CancellationView, latest_decision
        self.review()
        self.wizard.next()
        code = self.wizard.entries["code"].get()
        self.wizard.destroy()
        self.service.request_cancel(code, "Đổi lịch", expected_version=1)
        self.app.guard = lambda action: action()
        self.app.refresh = lambda: self.app.page.refresh()
        page = CancellationView(self.root, self.app)
        self.app.page = page
        page.select_booking(code)
        panel = page.resolve(True)
        panel.reason.insert(0, "Khách xác nhận hủy")
        with patch.object(messagebox, "askyesno", return_value=False):
            panel.save_button.invoke()
        self.assertIs(page.draft, panel)
        self.assertEqual(panel.reason.get(), "Khách xác nhận hủy")
        self.assertTrue(self.service.list_bookings()[0]["cancel_request"])
        with patch.object(messagebox, "askyesno", return_value=True):
            panel.save_button.invoke()
        self.assertFalse(page.records)
        page.status_filter.set("Đã xử lý")
        page.refresh()
        self.assertIn(code, page.records)
        self.assertEqual(latest_decision(page.records[code])["action"], "cancel_approved")
        self.assertEqual(next(d for d in self.service.search() if d["code"] == "HUE01")["remaining"], 12)
        with self.assertRaises(ValueError):
            page.resolve(True)
        page.destroy()

    def test_invalid_contact_retains_fields(self):
        self.complete_people()
        self.wizard.entries["email"].delete(0, "end")
        self.wizard.entries["email"].insert(0, "invalid")
        self.wizard.next()
        self.assertEqual(self.wizard.step, 0)
        self.assertIn("email", self.wizard.error.cget("text"))
        self.assertEqual(len(self.wizard.passengers), 1)
        self.assertEqual(self.service.list_bookings(), [])

    def test_price_change_requires_review_again(self):
        self.review()
        def change(state):
            for band in state["tours"]["T-HUE"]["price_bands"]:
                band["price"] += 10000
        self.service.store.update(change)
        self.wizard.next()
        self.assertFalse(self.wizard.saved)
        self.assertIn("cập nhật", self.wizard.error.cget("text"))
        self.assertEqual(self.service.list_bookings(), [])
        self.wizard.next()
        self.assertTrue(self.wizard.saved)

    def test_lost_seat_is_checked_at_final_submit(self):
        self.review()
        passengers = [dict(name=f"Khach {i}", birth_date="1990-01-01") for i in range(12)]
        self.service.book("OTHER", "HUE01", dict(name="Other", email="other@test.vn", phone="0901234567"), passengers)
        self.wizard.next()
        self.assertFalse(self.wizard.saved)
        self.assertEqual(len(self.service.list_bookings()), 1)
        self.assertIn("chỗ", self.wizard.error.cget("text"))

    def test_cancellation_approval_and_rejection(self):
        self.review()
        self.wizard.next()
        code = self.wizard.entries["code"].get()
        self.service.request_cancel(code, "Thay đổi kế hoạch", expected_version=1)
        self.service.resolve_cancel(code, False, "Giữ lịch ban đầu", expected_version=2)
        self.assertEqual(self.service.list_bookings()[0]["status"], "confirmed")
        self.service.request_cancel(code, "Hủy theo yêu cầu", expected_version=3)
        self.service.resolve_cancel(code, True, "Đã xác minh", expected_version=4)
        self.assertEqual(self.service.list_bookings()[0]["status"], "cancelled")
        self.assertEqual(next(d for d in self.service.search() if d["code"] == "HUE01")["remaining"], 12)
