"""Order scopes and report comparison preserve data while users change views."""
import unittest
from unittest.mock import patch

from gui.bookings import BookingView, CancellationView
from gui.reports import ReportView
from tests import test_phase27_views as fixtures


class OperationsStudioTests(unittest.TestCase):
    setUp = fixtures.Phase27ViewTests.setUp
    page = fixtures.Phase27ViewTests.page

    def test_queue_search_preserves_pending_counts_and_refuses_to_drop_reason(self):
        self.service.book("B1", "D1", self.contact, self.people)
        self.service.request_reduction("B1", [1], "Un client absent", 1)
        page = self.page(CancellationView)
        page.choose_queue("Giảm khách")
        self.assertEqual(page.summary_values[1].cget("text"), "1")
        page.query.insert(0, "not present")
        page.refresh()
        self.assertFalse(page.records)
        self.assertEqual(page.summary_values[1].cget("text"), "1")
        page.query.delete(0, "end")
        page.refresh()
        page.select_booking("B1")
        panel = page.resolve_reduction(page.records["B1"], False)
        panel.reason.insert(0, "Keep this unsaved reason")
        before = self.store.read()
        with patch("gui.bookings.messagebox.askyesno", return_value=False):
            page.choose_queue("Chờ duyệt")
        self.assertEqual(page.status_filter.get(), "Giảm khách")
        self.assertIs(page.draft, panel)
        self.assertEqual(panel.reason.get(), "Keep this unsaved reason")
        self.assertEqual(self.store.read(), before)

    def test_report_sort_compares_numbers_and_preserves_selected_departure(self):
        self.service.book("B1", "D1", self.contact, self.people)
        self.service.create_departure("D2", "T1", "2027-02-01T08:00", 12, 100, 0)
        page = ReportView(self.root, self.app)
        page.open_chart_row("D1")
        before = self.store.read()
        page.sort_results("cost")
        self.assertEqual(page.rows[0]["code"], "D2")
        self.assertEqual(page.table.tree.selection(), ("D1",))
        self.assertIn("D1", page.selected_summary.cget("text"))
        self.assertIn("2/10", page.selection_note.cget("text"))
        state = page.navigation_state()
        page.destroy()
        restored = ReportView(self.root, self.app)
        restored.restore_navigation(state)
        self.assertEqual(restored.navigation_state(), state)
        self.assertEqual(restored.rows[0]["code"], "D2")
        self.assertEqual(self.store.read(), before)
