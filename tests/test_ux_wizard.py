"""Chọn chuyến rồi nhập đoàn, ngày sinh phải do người dùng cung cấp."""
import unittest

from gui.booking_wizard import BookingWizard
from tests import test_redesign_booking as fixtures


class BookingExperienceTests(unittest.TestCase):
    setUp = fixtures.BookingWizardTests.setUp
    tearDown = fixtures.BookingWizardTests.tearDown

    def test_preselected_ticket_changes_view_without_discarding_draft(self):
        wizard = self.wizard
        self.assertFalse(wizard.search_expanded)
        self.assertTrue(wizard.trip_strip.winfo_manager())
        self.assertFalse(wizard.choice_section.winfo_manager())
        self.assertIn("HUE01", wizard.strip_facts.cget("text"))
        wizard.entries["name"].insert(0, "Khách đang nhập")
        wizard.passengers.append(dict(name="An", birth_date="1990-01-01"))
        wizard.expand_search()
        self.assertTrue(wizard.choice_section.winfo_manager())
        wizard.collapse_search()
        self.assertEqual(wizard.entries["name"].get(), "Khách đang nhập")
        self.assertEqual(len(wizard.passengers), 1)
        self.assertEqual(self.service.list_bookings(), [])

    def test_default_search_remains_open_until_explicit_choice(self):
        self.wizard.destroy()
        self.wizard = wizard = BookingWizard(self.root, self.app)
        wizard.pack()
        self.root.update()
        self.assertTrue(wizard.search_expanded)
        self.assertTrue(wizard.choice_section.winfo_manager())
        code = next(iter(wizard.records))
        wizard.trip_options.select(code, focus=False)
        self.assertTrue(wizard.search_expanded)
        wizard.trip_options.activate(code)
        self.assertFalse(wizard.search_expanded)

    def test_missing_birth_is_not_changed_on_focusout_and_today_can_be_selected(self):
        wizard = self.wizard
        wizard.new_person()
        wizard.person_name.insert(0, "Em bé")
        self.assertEqual(wizard.person_birth.get(), "")
        wizard.person_birth.drop_down()
        self.root.update()
        popup = wizard.person_birth.grab_current()
        self.assertEqual(popup.title(), "Chọn ngày")
        popup.destroy()
        self.assertEqual(wizard.person_birth.get(), "")
        wizard.person_birth.event_generate("<FocusOut>")
        self.root.update()
        self.assertEqual(wizard.person_birth.get(), "")
        with self.assertRaisesRegex(ValueError, "ngày sinh"):
            wizard.add_person()
        self.assertEqual(wizard.passengers, [])
        wizard.person_birth.set_date(self.service.now().date())
        wizard.add_person()
        self.assertEqual(wizard.passengers[0]["birth_date"], self.service.now().date().isoformat())
        self.assertEqual(wizard.person_birth.get(), "")
        self.assertEqual(self.service.list_bookings(), [])
