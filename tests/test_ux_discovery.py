"""Đối chiếu gợi ý và chặn kết quả đã cũ trước khi mở đợt."""
import unittest
from unittest.mock import patch

from gui.discovery import recommendation_dialog
from tests import test_stage3_gui as fixtures


class RecommendationWorkspaceTests(unittest.TestCase):
    setUp = fixtures.AdvancedViewTests.setUp

    def dialog(self):
        dialog = recommendation_dialog(self.app.show("Quản lý Tour"))
        dialog.save_button.invoke()
        self.root.update()
        return dialog

    def test_first_result_has_reason_and_enter_opens_exact_departure(self):
        dialog = self.dialog()
        code = next(iter(dialog.result_rows))
        self.assertEqual(dialog.result_table.selected(), code)
        self.assertEqual(dialog.open_result.cget("text"), "Xem đợt " + code)
        self.assertFalse(dialog.open_result.instate(["disabled"]))
        dialog.result_table.tree.focus_force()
        dialog.result_table.tree.event_generate("<Return>")
        self.root.update()
        self.assertEqual(self.app.current, "Đợt khởi hành")
        self.assertEqual(self.app.page.selected_code, code)
        self.assertFalse(dialog.winfo_exists())

    def test_changed_criteria_keep_results_and_require_new_search(self):
        dialog = self.dialog()
        before = dict(dialog.result_rows)
        dialog.entries["budget"].insert(0, "500000")
        self.assertEqual(dialog.result_rows, before)
        self.assertTrue(dialog.open_result.instate(["disabled"]))
        dialog.result_table.tree.focus_force()
        dialog.result_table.tree.event_generate("<Return>")
        self.root.update()
        self.assertTrue(dialog.winfo_exists())
        self.assertIn("Nhu cầu đã đổi", dialog.error.cget("text"))
        dialog.save_button.invoke()
        self.root.update()
        self.assertEqual(dialog.result_criteria["budget"], "500000")
        self.assertFalse(dialog.open_result.instate(["disabled"]))

    def test_stale_availability_is_rechecked_and_empty_results_are_safe(self):
        dialog = self.dialog()
        with patch.object(self.service, "available_departures", return_value=[]):
            dialog.open_result.invoke()
        self.assertTrue(dialog.winfo_exists())
        self.assertIn("không còn nhận đủ", dialog.error.cget("text"))
        with patch.object(self.service, "recommend", return_value=[]):
            dialog.save_button.invoke()
        self.root.update()
        self.assertFalse(dialog.result_rows)
        self.assertFalse(dialog.result_table.tree.get_children())
        self.assertTrue(dialog.open_result.instate(["disabled"]))
        self.assertIn("Không có chuyến", dialog.result_table.note.cget("text"))
