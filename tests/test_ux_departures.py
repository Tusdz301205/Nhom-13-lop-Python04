"""Không làm lệch tiêu chí, dữ liệu đang chọn hoặc nháp của điều hành viên."""
import unittest
from unittest.mock import patch
from gui.departures import DepartureView
from tests import test_catalog_navigation_ux as fixtures


class DepartureWorkspaceTests(unittest.TestCase):
    setUp = fixtures.CatalogNavigationTests.setUp

    def view(self):
        page = DepartureView(self.root, self.app)
        page.pack(fill="both", expand=True)
        self.root.update()
        return page

    def test_keep_context_when_user_declines_clear_and_recover_on_back(self):
        view = self.view()
        view.filters["destination"].insert(0, "Huế")
        view.filters["max_price"].insert(0, "3000000")
        view.only_seats.set(True)
        view.select_tour("T-HUE")
        view.focus_filters()
        draft = view.capacity()
        draft.entries["reason"].insert(0, "Tăng quy mô đoàn")
        before = view.navigation_state()
        rows = view.records.copy()
        with patch("gui.departures.messagebox.askyesno", return_value=False) as ask:
            view.clear_filters()
            ask.assert_called_once()
        self.assertEqual(view.filters["destination"].get(), "Huế")
        self.assertEqual(view.filters["max_price"].get(), "3000000")
        self.assertEqual(view.records, rows)
        self.assertIs(view.draft, draft)
        self.assertEqual(view.navigation_state(), before)
        view.destroy()
        restored = self.view()
        restored.restore_navigation(before)
        self.root.update()
        self.assertEqual(restored.navigation_state(), before)
        self.assertIn("Huế", restored.criteria.cget("text"))
        restored.clear_filters()
        self.assertFalse(restored.criteria.winfo_manager())
        self.assertEqual(self.store.path.read_bytes(), self.original)

    def test_sale_confirmation_and_unsaved_create(self):
        page = self.view()
        code = page.selected_code
        with patch("gui.departures.messagebox.askyesno", return_value=False) as ask:
            page.toggle()
            prompt = ask.call_args.args[1]
            self.assertIn(code, prompt)
            self.assertIn("Đóng bán" if page.records[code]["status"] == "open" else "Mở bán", prompt)
            dialog = page.create()
            dialog.entries["code"].insert(0, "NHAP")
            dialog.request_close()
            self.assertTrue(dialog.winfo_exists())
            self.assertEqual(ask.call_count, 2)
            dialog.destroy()
        self.assertEqual(self.store.path.read_bytes(), self.original)
