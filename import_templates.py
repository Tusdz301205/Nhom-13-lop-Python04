"""Tạo mẫu dữ liệu danh mục có thể đọc lại bằng bộ nhập CSV/XLSX."""
import csv
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from catalog_import import HEADERS

SAMPLE_ROWS = {
    "Destinations": [("DD-MAU", "Huế mẫu", "Thừa Thiên Huế", "Dữ liệu minh họa để thực hành import")],
    "Tours": [("T-MAU", "Khám phá Huế mẫu", "DD-MAU", 2, True)],
    "PriceBands": [("T-MAU", 0, 1, 0, False), ("T-MAU", 2, 11, 500000, False), ("T-MAU", 12, 120, 750000, True)],
    "Itinerary": [("T-MAU", 1, "08:00", "10:00", "Đại Nội", "Tham quan di sản"),
                  ("T-MAU", 2, "08:30", "10:30", "Sông Hương", "Khám phá điểm đến")],
    "Services": [("T-MAU", "AN", "Bữa ăn mẫu", 120000, "person"), ("T-MAU", "XE", "Xe đoàn mẫu", 400000, "order")],
}


def write_workbook(path, kind="tours"):
    """Mẫu có giá trị tĩnh, cột đúng parser và định dạng dễ đọc."""
    path = Path(path)
    workbook = Workbook()
    workbook.remove(workbook.active)
    names = ["Destinations"] if kind == "destinations" else list(HEADERS)
    for name in names:
        sheet = workbook.create_sheet(name)
        sheet.append(HEADERS[name])
        for row in SAMPLE_ROWS[name]:
            sheet.append(row)
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
        for cell in sheet[1]:
            cell.fill = PatternFill("solid", fgColor="344C42")
            cell.font = Font(name="Calibri", bold=True, color="FFFFFF")
            cell.alignment = Alignment(wrap_text=True, vertical="center")
        sheet.row_dimensions[1].height = 28
        for column in sheet.columns:
            width = min(48, max(16, max(len(str(cell.value or "")) for cell in column) + 2))
            sheet.column_dimensions[column[0].column_letter].width = width
            for cell in column[1:]:
                cell.font = Font(name="Calibri", size=11)
                cell.alignment = Alignment(wrap_text=True, vertical="top")
    with path.open("xb") as stream:
        workbook.save(stream)
    workbook.close()


def write_csv_examples(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name, rows in SAMPLE_ROWS.items():
        with (folder / (name + ".csv")).open("x", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(HEADERS[name])
            writer.writerows(rows)
