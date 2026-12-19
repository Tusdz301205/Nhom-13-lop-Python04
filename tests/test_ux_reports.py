"""Giữ ngữ cảnh thống kê và mở đúng số liệu, không làm thay đổi kho vận hành."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from gui.reports import ReportView
from tests import test_frontend_operator_flows as fixtures


class ReportExperienceTests(unittest.TestCase):
    setUp = fixtures.OperatorFlowTests.setUp

    def view(self):
        view = ReportView(self.root, self.app)
        view.pack(fill="both", expand=True)
        self.root.update()
        return view

    def test_back_restores_applied_scope_chart_metric_and_selected_row(self):
        page = self.view()
        page.month.set("2027-01")
        self.assertTrue(page.apply_period())
        page.query.search_variable.set("D1")
        page.metric.set("Lấp đầy")
        page.draw()
        page.open_chart_row("D1")
        state = page.navigation_state()
        page.month.set("invalid draft")
        page.destroy()
        restored = self.view()
        restored.restore_navigation(state)
        self.assertEqual(restored.navigation_state(), state)
        self.assertEqual(restored.table.tree.selection(), ("D1",))
        self.assertIn("1 đợt", restored.scope.cget("text"))
        self.assertIn("2027-01", restored.scope.cget("text"))

    def test_chart_keyboard_drilldown_and_empty_state(self):
        page = self.view()
        before = self.store.read()
        self.assertTrue(page.canvas.find_withtag("departure-0"))
        page.chart_choice.current(0)
        page.chart_choice.event_generate("<<ComboboxSelected>>")
        self.root.update()
        self.assertEqual(page.notebook.index(page.notebook.select()), 1)
        self.assertEqual(page.table.tree.selection(), ("D1",))
        self.assertFalse(page.row_finance.instate(["disabled"]))
        page.query.search_variable.set("không có")
        self.assertEqual(page.rows, [])
        self.assertIn("0 đợt", page.scope.cget("text"))
        self.assertTrue(page.row_finance.instate(["disabled"]))
        self.assertEqual(self.store.read(), before)

    def test_export_contains_only_visible_scope_and_refuses_store_path(self):
        page = self.view()
        self.app.toast = lambda _: None
        self.service.create_departure("D2", "T1", "2027-02-01T08:00", 8, 20, 3)
        page.query.search_variable.set("D1")
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "result.json"
            with patch("gui.reports.filedialog.asksaveasfilename", return_value=str(output)):
                page.export("json")
            self.assertEqual([r["code"] for r in json.loads(output.read_text(encoding="utf8"))], ["D1"])
            protected = Path(folder) / "tours.json"
            protected.write_text("original", encoding="utf8")
            self.store.path = protected
            with patch("gui.reports.filedialog.asksaveasfilename", return_value=str(protected)):
                with self.assertRaisesRegex(ValueError, "kho dữ liệu"):
                    page.export("json")
            self.assertEqual(protected.read_text(encoding="utf8"), "original")
