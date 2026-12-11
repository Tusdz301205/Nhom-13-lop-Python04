"""Kiểm luồng nhập từ nút trên màn danh mục và vai trò của phiên thật."""
from pathlib import Path
import time
import unittest
from unittest.mock import patch

from service import TourService
from storage import JsonStore
from gui.catalog_import import CatalogImportDialog
from tests import test_stage3_gui as views


class ImportDialogTests(unittest.TestCase):
    setUp = views.AdvancedViewTests.setUp

    def wait_for_result(self, dialog):
        deadline = time.monotonic() + 15
        while dialog.busy and time.monotonic() < deadline:
            self.root.update()
            time.sleep(0.01)
        self.assertFalse(dialog.busy, "Luồng nhập chưa trả kết quả về Tk")

    def test_admin_preview_cancel_confirm_then_reject_duplicate(self):
        self.root.geometry("940x600")
        view = self.app.show("Quản lý Tour")
        view.import_button.invoke()
        self.root.update()
        dialog = next(child for child in self.root.winfo_children() if isinstance(child, CatalogImportDialog))
        self.assertTrue(dialog.save_button.winfo_ismapped())
        sample = Path(__file__).resolve().parents[1] / "examples/import_catalog/tour_mau.xlsx"
        before = self.service.store.path.read_bytes()
        dialog.kind.current(1)
        with patch("gui.catalog_import.filedialog.askopenfilename", return_value=str(sample)):
            dialog.choose_button.invoke()
            self.wait_for_result(dialog)
            self.assertEqual(dialog.preview_tabs.select(), str(dialog.preview_panel))
            tree = dialog.records_table.tree
            actual = [tuple(tree.item(k, "values")) for k in tree.get_children()]
            self.assertEqual([row[0:2] for row in actual], [("Điểm đến", "DD-MAU"), ("Tour", "T-MAU")])
            self.assertEqual(actual[0][2], "Huế mẫu")
            self.assertTrue(all(row[-1].isdigit() for row in actual))
            self.assertIn("Đại Nội", dialog.records_text.get("1.0", "end"))
            self.assertEqual(before, self.service.store.path.read_bytes())
            with patch("gui.catalog_import.messagebox.askyesno", return_value=False):
                dialog.save_button.invoke()
            self.assertEqual(before, self.service.store.path.read_bytes())
            with patch("gui.catalog_import.messagebox.askyesno", return_value=True) as confirm:
                dialog.save_button.invoke()
                dialog.save_button.invoke()
                self.wait_for_result(dialog)
                confirm.assert_called_once()
            state = self.service.store.read()
            self.assertEqual(state["tours"]["T-MAU"]["destination_id"], "DD-MAU")
            self.assertEqual(state["destinations"]["DD-MAU"]["name"], "Huế mẫu")
            self.assertIn("Đã nhập 2", dialog.summary.cget("text"))
            dialog.choose_button.invoke()
            self.wait_for_result(dialog)
            self.assertTrue(dialog.save_button.instate(["disabled"]))
            self.assertTrue(dialog.preview.errors)
            self.assertEqual(dialog.preview_tabs.select(), str(dialog.errors_text.master))
            self.assertIn("dòng", dialog.errors_text.get("1.0", "end"))
            self.assertIn("Từ chối cả lô 2", dialog.summary.cget("text"))
        dialog.destroy()

    def test_import_then_rename_and_reopen_from_disk(self):
        self.app.show("Quản lý Tour")
        view = self.app.page
        dialog = CatalogImportDialog(view)
        sample = Path(__file__).resolve().parents[1] / "examples/import_catalog/tour_mau.xlsx"
        dialog.kind.current(1)
        with patch("gui.catalog_import.filedialog.askopenfilename", return_value=str(sample)):
            dialog.choose_button.invoke()
            self.wait_for_result(dialog)
        with patch("gui.catalog_import.messagebox.askyesno", return_value=True):
            dialog.save_button.invoke()
            self.wait_for_result(dialog)
        dialog.destroy()
        view.refresh()
        view.select_tour("T-MAU")
        self.assertEqual(view.selected_code, "T-MAU")
        editor = view.edit(True)
        editor.entries["name"].delete(0, "end")
        editor.entries["name"].insert(0, "Tour mẫu đã chỉnh")
        editor.save_button.invoke()
        self.assertIsNone(view.editor)
        reopened = TourService(JsonStore(self.service.store.path), self.session)
        restored = next(tour for tour in reopened.list_tours() if tour["code"] == "T-MAU")
        self.assertEqual(restored["name"], "Tour mẫu đã chỉnh")
        self.assertEqual(restored["destination_id"], "DD-MAU")


    def test_large_csv_preview_keeps_tk_responsive(self):
        source = self.folder / "many.csv"
        source.write_text("code,name,province,description\n" + "".join(
            f"LOAD-{i},Điểm đến {i},Huế,\n" for i in range(1000)), encoding="utf8")
        view = self.app.show("Quản lý Tour")
        dialog = CatalogImportDialog(view)
        before = self.service.store.path.read_bytes()
        ticks = []
        with patch("gui.catalog_import.filedialog.askopenfilename", return_value=str(source)):
            dialog.choose_button.invoke()
            self.root.after(1, lambda: ticks.append(dialog.busy))
            self.wait_for_result(dialog)
        self.assertEqual(ticks, [True])
        self.assertIn("1000 bản ghi hợp lệ", dialog.summary.cget("text"))
        self.assertEqual(before, self.service.store.path.read_bytes())
        dialog.destroy()

    def test_staff_cannot_open_import(self):
        self.session.create_user("Staff", "private-test-123")
        self.session.login("Staff", "private-test-123")
        self.app.home()
        view = self.app.show("Quản lý Tour")
        self.assertFalse(hasattr(view, "import_button"))
        with self.assertRaises(PermissionError):
            CatalogImportDialog(view)
