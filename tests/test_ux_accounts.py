"""Chính sách hủy và biểu mẫu tài khoản có vòng đời bản nháp riêng."""
import unittest
from tkinter import ttk
from unittest.mock import patch

from tests import test_stage3_gui as fixtures
from tests.test_task_navigation import descendants


class AccountExperienceTests(unittest.TestCase):
    setUp = fixtures.AdvancedViewTests.setUp

    def view(self):
        return self.app.show("Tài khoản")

    def test_declining_navigation_keeps_policy_without_writing(self):
        page = self.view()
        before = self.service.store.path.read_bytes()
        page.hours.delete(0, "end")
        page.hours.insert(0, "48")
        self.assertTrue(page.policy_changed())
        self.assertIn("chưa lưu", page.policy_dirty_note.cget("text"))
        with patch("gui.accounts.messagebox.askyesno", return_value=False) as ask:
            self.app.show("Tổng quan")
            self.app.logout()
            self.assertEqual(ask.call_count, 2)
        self.assertIs(self.app.page, page)
        self.assertEqual(page.hours.get(), "48")
        self.assertEqual(self.service.store.path.read_bytes(), before)
        page.revert_policy()
        self.assertFalse(page.policy_changed())
        self.assertEqual(self.service.store.path.read_bytes(), before)

    def test_form_discard_keeps_policy_draft_and_clears_password(self):
        page = self.view()
        page.hours.delete(0, "end")
        page.hours.insert(0, "48")
        panel = page.create()
        panel.entries["username"].insert(0, "Unfinished")
        panel.entries["password"].insert(0, "draft-password")
        with patch("gui.accounts.messagebox.askyesno", return_value=True) as ask:
            button = next(w for w in descendants(panel) if isinstance(w, ttk.Button) and w.cget("text") == "Hủy nhập")
            button.invoke()
            ask.assert_called_once()
        self.assertIsNone(page.draft)
        self.assertTrue(page.policy_changed())
        self.assertEqual(page.hours.get(), "48")
        self.assertNotIn("Unfinished", [user["username"] for user in self.session.list_users()])

    def test_saving_policy_marks_it_current_and_invalid_value_keeps_draft(self):
        page = self.view()
        page.auto.invoke()
        page.hours.delete(0, "end")
        page.hours.insert(0, "48")
        page.save_policy()
        self.assertFalse(page.policy_changed())
        self.assertEqual(self.service.get_cancel_policy()["hours"], 48)
        before = self.service.store.path.read_bytes()
        page.hours.delete(0, "end")
        page.hours.insert(0, "abc")
        with self.assertRaises(ValueError):
            page.save_policy()
        self.assertTrue(page.policy_changed())
        self.assertEqual(self.service.store.path.read_bytes(), before)
        page.revert_policy()
        self.assertEqual(page.hours.get(), "48")
        self.assertFalse(page.policy_changed())
