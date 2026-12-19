"""Dữ liệu từ ngoài phải được xem và chọn trước khi ghi."""
from threading import Event
import unittest
from unittest.mock import patch

from gui.catalog_import import CatalogImportDialog
from gui.destination_api import OnlineDestinationDialog
from tests import test_stage3_import_gui as fixtures


class ExternalPreviewTests(unittest.TestCase):
    setUp = fixtures.ImportDialogTests.setUp
    wait_for_result = fixtures.ImportDialogTests.wait_for_result

    def test_user_cannot_dismiss_commit_before_it_reports_result(self):
        dialog = CatalogImportDialog(self.app.show("Quản lý Tour"))
        before = self.service.store.path.read_bytes()
        finished = Event()

        def simulated_write():
            finished.wait(5)
            return dict(imported=2, rejected=0)

        dialog.start_job("commit", simulated_write)
        try:
            dialog.request_close()
            self.assertTrue(dialog.winfo_exists())
            self.assertIn("Đang ghi", dialog.summary.cget("text"))
        finally:
            finished.set()
        self.wait_for_result(dialog)
        self.assertIn("Đã nhập 2", dialog.summary.cget("text"))
        dialog.request_close()
        self.assertFalse(dialog.winfo_exists())
        self.assertEqual(self.service.store.path.read_bytes(), before)

    def test_api_selection_shows_source_and_pasted_query_invalidates_it(self):
        dialog = OnlineDestinationDialog(self.app.show("Quản lý Tour"), lambda: None)
        dialog.query.insert(0, "Huế")
        dialog.search_query = "Huế"
        row = dict(name="Huế", code="GEO-101", province="Huế", description="GeoNames · 101")
        dialog.rows = {"GEO-101": row}
        dialog.table.fill([("GEO-101", ("Huế", "Huế", "GEO-101"))])
        dialog.table.tree.selection_set("GEO-101")
        self.root.update()
        self.assertIn("GeoNames", dialog.selection_info.cget("text"))
        self.assertFalse(dialog.save_button.instate(["disabled"]))
        dialog.query.insert("end", " mới")
        self.assertTrue(dialog.save_button.instate(["disabled"]))
        with patch.object(self.service, "save_destination") as save:
            dialog.save_button.invoke()
            save.assert_not_called()
        dialog.destroy()
