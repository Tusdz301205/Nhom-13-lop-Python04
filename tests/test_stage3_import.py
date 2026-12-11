"""Nhập CSV/XLSX theo lô, lỗi giữa lô không thay kho hoặc snapshot."""
import csv
from dataclasses import FrozenInstanceError
from datetime import time
import json
from pathlib import Path
import shutil
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from catalog_import import HEADERS, read_import_tables
from storage import JsonStore, StorageError
from tests import test_phase2_departures as baseline


class CatalogImportTests(unittest.TestCase):
    def setUp(self):
        baseline.DepartureTests.setUp(self)
        # A second save creates a genuine previous revision for backup assertions.
        self.service.save_destination("BASE", "Điểm nền", "Huế")

    def examples(self):
        target = self.store.path.parent / "input"
        shutil.copytree(Path(__file__).resolve().parents[1] / "examples/import_catalog", target)
        return target

    def raw_csv(self, path, header, rows):
        with path.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(header)
            writer.writerows(rows)

    def test_csv_preview_is_read_only_then_atomic_commit_and_reopen(self):
        source = self.examples() / "Tours.csv"
        before = self.store.path.read_bytes(), self.store.backup_path.read_bytes()
        preview = self.service.preview_import(source, "tours")
        self.assertFalse(preview.errors, preview.errors)
        self.assertIn("Đại Nội", preview.records_json)
        self.assertEqual(before, (self.store.path.read_bytes(), self.store.backup_path.read_bytes()))
        with self.assertRaises(FrozenInstanceError):
            preview.tables_json = "{}"
        self.assertEqual(self.service.commit_import(preview), dict(imported=2, rejected=0))
        state = JsonStore(self.store.path).read()
        self.assertEqual(state["tours"]["T-MAU"]["days"], 2)
        self.assertEqual(state["tours"]["T-MAU"]["destination_id"], "DD-MAU")
        self.service.create_departure("IMP", "T-MAU", "2027-01-04T08:00", 5)
        self.service.set_departure_open("IMP", True)
        self.assertIn("IMP", [r["code"] for r in self.service.available_departures()])
        row = next(r for r in self.service.recommend(2, day="2027-01-04") if r["code"] == "IMP")
        self.assertEqual((row["tour_code"], row["estimate"]), ("T-MAU", 1500000))
        self.assertEqual(self.service.quote("IMP", self.people, ["AN", "XE"])["total"], 1890000)
        output = source.with_name("chuong-trinh.html")
        self.service.export_program(output, departure_code="IMP")
        html = output.read_text(encoding="utf8")
        for expected in ("Ngày 2", "Sông Hương", "Đại Nội", "Bữa ăn mẫu"):
            self.assertIn(expected, html)

    def test_xlsx_tour_and_destinations_both_readable(self):
        folder = self.examples()
        for name, kind in (("tour_mau.xlsx", "tours"), ("diem_den_mau.xlsx", "destinations")):
            with self.subTest(name=name):
                preview = self.service.preview_import(folder / name, kind)
                self.assertFalse(preview.errors)
                records = json.loads(preview.records_json)
                self.assertEqual(len(records), 2 if kind == "tours" else 1)
        self.service.commit_import(self.service.preview_import(folder / "diem_den_mau.xlsx", "destinations"))
        self.assertEqual(self.store.read()["destinations"]["DD-MAU"]["name"], "Huế mẫu")

    def test_header_empty_missing_and_extension_errors(self):
        folder = self.examples()
        for name, content in (("empty.csv", ""), ("header.csv", "code,name\nA,B\n"), ("only.csv", ",".join(HEADERS["Destinations"]))):
            path = folder / name
            path.write_text(content, encoding="utf8")
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.service.preview_import(path, "destinations")
        with self.assertRaises(FileNotFoundError):
            self.service.preview_import(folder / "missing.xlsx", "destinations")
        path = folder / "old.xls"
        path.write_bytes(b"not supported")
        with self.assertRaisesRegex(ValueError, "CSV"):
            self.service.preview_import(path, "destinations")

    def test_invalid_middle_row_rejects_whole_batch_with_source_line(self):
        folder = self.examples()
        path = folder / "Destinations.csv"
        self.raw_csv(path, HEADERS["Destinations"], [("D-A", "Điểm A", "Huế", ""), ("D-B", "", "Huế", ""), ("D-C", "Điểm C", "Huế", "")])
        before = self.store.path.read_bytes(), self.store.backup_path.read_bytes()
        preview = self.service.preview_import(path, "destinations")
        self.assertEqual(len(json.loads(preview.records_json)), 2)
        self.assertIn("dòng 3", preview.errors[0])
        with self.assertRaisesRegex(ValueError, "còn lỗi"):
            self.service.commit_import(preview)
        self.assertEqual(before, (self.store.path.read_bytes(), self.store.backup_path.read_bytes()))

    def test_duplicate_codes_and_changed_catalog_require_new_preview(self):
        source = self.examples() / "Tours.csv"
        preview = self.service.preview_import(source, "tours")
        self.service.save_destination("DD2", "Khác", "Huế")
        with self.assertRaisesRegex(ValueError, "đã thay đổi"):
            self.service.commit_import(preview)
        preview = self.service.preview_import(source, "tours")
        self.service.commit_import(preview)
        again = self.service.preview_import(source, "tours")
        self.assertTrue(again.errors)
        with self.assertRaises(ValueError):
            self.service.commit_import(again)

    def test_bad_integer_and_missing_link_have_context(self):
        folder = self.examples()
        self.raw_csv(folder / "Tours.csv", HEADERS["Tours"], [("BAD", "Sai", "absent", "2.5", "true")])
        preview = self.service.preview_import(folder / "Tours.csv", "tours")
        self.assertTrue(any("Tours, dòng 2" in error for error in preview.errors))
        self.assertTrue(any("không nằm" in error for error in preview.errors))
        self.raw_csv(folder / "Tours.csv", HEADERS["Tours"], [("T-MAU", "Sai", "DD-MAU", "2.5", "true")])
        preview = self.service.preview_import(folder / "Tours.csv", "tours")
        self.assertTrue(any("số nguyên" in error for error in preview.errors))

    def test_locked_tour_is_never_overwritten(self):
        original = self.service.book("B", "D1", self.contact, self.people)
        folder = self.examples()
        for path in folder.glob("*.csv"):
            path.write_text(path.read_text(encoding="utf-8-sig").replace("T-MAU", "T1"), encoding="utf-8-sig")
        before = self.store.path.read_bytes(), self.store.backup_path.read_bytes()
        preview = self.service.preview_import(folder / "Tours.csv", "tours")
        self.assertTrue(any("đã tồn tại" in error for error in preview.errors))
        with self.assertRaises(ValueError):
            self.service.commit_import(preview)
        self.assertEqual(before, (self.store.path.read_bytes(), self.store.backup_path.read_bytes()))
        self.assertEqual(self.store.read()["bookings"]["B"], original)

    def test_failed_write_keeps_main_and_backup(self):
        preview = self.service.preview_import(self.examples() / "tour_mau.xlsx", "tours")
        before = self.store.path.read_bytes(), self.store.backup_path.read_bytes()
        with patch("storage.os.replace", side_effect=OSError("disk failed")), self.assertRaises(StorageError):
            self.service.commit_import(preview)
        self.assertEqual(before, (self.store.path.read_bytes(), self.store.backup_path.read_bytes()))

    def test_admin_required_at_both_steps(self):
        source = self.examples() / "Tours.csv"
        preview = self.service.preview_import(source, "tours")
        self.session.role = "User"
        with self.assertRaises(PermissionError):
            self.service.preview_import(source, "tours")
        with self.assertRaises(PermissionError):
            self.service.commit_import(preview)

    def test_wrong_sheet_formulas_and_malformed_zip(self):
        from openpyxl import load_workbook
        folder = self.examples()
        path = folder / "tour_mau.xlsx"
        workbook = load_workbook(path)
        workbook["Tours"]["B2"] = "=1+1"
        workbook.save(path)
        workbook.close()
        with self.assertRaisesRegex(ValueError, "công thức"):
            self.service.preview_import(path, "tours")
        with self.assertRaisesRegex(ValueError, "sheet"):
            self.service.preview_import(folder / "diem_den_mau.xlsx", "tours")
        bad = folder / "bad.xlsx"
        bad.write_bytes(b"broken")
        with self.assertRaisesRegex(ValueError, "không hợp lệ"):
            self.service.preview_import(bad, "tours")

    def test_excel_time_seconds_preserved_and_understated_dimension_checked(self):
        from openpyxl import load_workbook
        folder = self.examples()
        path = folder / "tour_mau.xlsx"
        workbook = load_workbook(path)
        workbook["Itinerary"]["C2"] = time(8, 0, 30)
        workbook.save(path)
        workbook.close()
        tables = read_import_tables(path, "tours")
        self.assertEqual(tables["Itinerary"][0]["start"], "08:00:30")
        bad = folder / "dimensions.xlsx"
        with ZipFile(path) as source, ZipFile(bad, "w") as target:
            for info in source.infolist():
                data = source.read(info.filename)
                if info.filename == "xl/worksheets/sheet1.xml":
                    data = data.replace(b'<dimension ref="A1:D2"/>', b'<dimension ref="A1:A1"/>')
                target.writestr(info, data)
        self.assertEqual(len(read_import_tables(bad, "tours")["Destinations"]), 1)

    def test_row_limit_applies_while_reading(self):
        folder = self.examples()
        with patch("catalog_import.MAX_ROWS", 1), self.assertRaisesRegex(ValueError, "giới hạn|vượt"):
            self.service.preview_import(folder / "Tours.csv", "tours")
