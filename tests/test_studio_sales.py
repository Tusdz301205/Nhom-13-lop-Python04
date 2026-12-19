"""Lối tắt nhập liệu giữ báo giá và nháp trên cùng đơn đang soạn."""
import unittest

from gui.widgets import money
from tests import test_redesign_booking as fixtures


class SalesWorkspaceTests(unittest.TestCase):
    setUp = fixtures.BookingWizardTests.setUp
    tearDown = fixtures.BookingWizardTests.tearDown
    complete_people = fixtures.BookingWizardTests.complete_people

    def test_section_shortcuts_keep_reviewed_passengers_without_saving(self):
        self.complete_people()
        wizard = self.wizard
        for option in wizard.selected_services.values():
            option.value.set(True)
        wizard.next()
        self.assertEqual(wizard.step, 1)
        quote = wizard.displayed
        wizard.go_to_section("contact")
        self.assertEqual(wizard.step, 0)
        self.assertEqual(wizard.entries["name"].get(), "Nguyen Van A")
        wizard.go_to_section("people")
        wizard.go_to_section("services")
        self.assertEqual(wizard.quote(), quote)
        self.assertIn(money(quote["total"]), wizard.flow_total.cget("text"))
        self.assertEqual(self.service.list_bookings(), [])

    def test_final_confirmation_disables_section_changes(self):
        self.complete_people()
        wizard = self.wizard
        wizard.next()
        wizard.next()
        self.assertTrue(wizard.saved, wizard.error.cget("text"))
        self.assertTrue(all(link.instate(["disabled"]) for link in wizard.section_links))
        wizard.go_to_section("contact")
        self.assertEqual(wizard.step, 1)
        self.assertEqual(len(self.service.list_bookings()), 1)
