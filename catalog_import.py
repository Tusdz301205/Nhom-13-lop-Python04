"""Đọc bảng CSV/XLSX có giới hạn, giữ số dòng để báo lỗi nhập danh mục."""
import csv
from datetime import time
from pathlib import Path
import re
from zipfile import BadZipFile, ZipFile
from xml.etree.ElementTree import ParseError

HEADERS = {
    "Destinations": ("code", "name", "province", "description"),
    "Tours": ("code", "name", "destination_code", "days", "active"),
    "PriceBands": ("tour_code", "min_age", "max_age", "price", "is_adult"),
    "Itinerary": ("tour_code", "day", "start", "end", "place", "description"),
    "Services": ("tour_code", "code", "name", "price", "unit"),
}
MAX_FILE_BYTES = 8 * 1024 * 1024
MAX_EXPANDED_BYTES = 32 * 1024 * 1024
MAX_ROWS = 2000
MAX_CELL_LENGTH = 2000


def _check_file(path):
    if path.stat().st_size > MAX_FILE_BYTES:
        raise ValueError(f"{path.name}: tệp vượt giới hạn 8 MiB.")


def _text(value):
    if value is None:
        return ""
    if isinstance(value, time):
        return value.isoformat()
    result = str(value).strip()
    if len(result) > MAX_CELL_LENGTH:
        raise ValueError("Ô dữ liệu vượt 2.000 ký tự.")
    return result


def _table(name, rows):
    iterator = iter(rows)
    header = next(iterator, None)
    expected = HEADERS[name]
    if header is None or tuple(_text(value) for value in header) != expected:
        raise ValueError(f"{name}, dòng 1: header phải là {','.join(expected)}.")
    records = []
    for line, values in enumerate(iterator, 2):
        if not any(value is not None and str(value).strip() for value in values):
            continue
        if len(records) >= MAX_ROWS:
            raise ValueError(f"{name}: vượt giới hạn {MAX_ROWS} dòng dữ liệu.")
        if len(values) != len(expected):
            raise ValueError(f"{name}, dòng {line}: số cột không đúng header.")
        try:
            record = {key: _text(value) for key, value in zip(expected, values)}
        except ValueError as exc:
            raise ValueError(f"{name}, dòng {line}: {exc}") from exc
        records.append(dict(record, _row=line))
    return records


def read_import_tables(path, kind: str) -> dict:
    """CSV Tour dùng các tệp liên kết cùng thư mục; XLSX dùng các sheet tương ứng."""
    path = Path(path)
    if kind not in {"destinations", "tours"}:
        raise ValueError("Chọn loại Điểm đến hoặc Tour.")
    _check_file(path)
    required = {"Destinations"} if kind == "destinations" else {"Tours", "PriceBands", "Itinerary"}
    permitted = required if kind == "destinations" else set(HEADERS)
    tables = {}
    if path.suffix.lower() == ".csv":
        files = {"Destinations": path} if kind == "destinations" else {"Tours": path}
        if kind == "tours":
            for name in ("Destinations", "PriceBands", "Itinerary", "Services"):
                candidate = path.with_name(name + ".csv")
                if candidate.exists() or name in required:
                    files[name] = candidate
        total = 0
        for name, source in files.items():
            _check_file(source)
            total += source.stat().st_size
            if total > MAX_FILE_BYTES:
                raise ValueError("Bộ CSV vượt giới hạn tổng 8 MiB.")
            try:
                with source.open(encoding="utf-8-sig", newline="") as stream:
                    tables[name] = _table(name, csv.reader(stream, strict=True))
            except (UnicodeError, csv.Error) as exc:
                raise ValueError(f"{source.name}: CSV phải là UTF-8 và đúng định dạng.") from exc
    elif path.suffix.lower() == ".xlsx":
        from openpyxl import load_workbook
        try:
            with ZipFile(path) as archive:
                members = archive.infolist()
                if len(members) > 100 or sum(item.file_size for item in members) > MAX_EXPANDED_BYTES:
                    raise ValueError("Workbook vượt giới hạn giải nén 32 MiB hoặc 100 thành phần.")
                if any("vbaproject" in item.filename.lower() for item in members):
                    raise ValueError("Workbook có macro không được nhập.")
            workbook = load_workbook(path, read_only=True, data_only=False, keep_links=False)
        except (BadZipFile, KeyError, ParseError, TypeError, OSError, ValueError) as exc:
            raise ValueError("Tệp XLSX không hợp lệ.") from exc
        try:
            names = set(workbook.sheetnames)
            if not required <= names or not names <= permitted:
                raise ValueError("Workbook thiếu sheet bắt buộc hoặc có sheet ngoài mẫu đã chọn.")
            for name in workbook.sheetnames:
                sheet = workbook[name]
                if (sheet.max_row or 0) > MAX_ROWS + 1 or (sheet.max_column or 0) > len(HEADERS[name]):
                    raise ValueError(f"{name}: vượt số dòng/cột của mẫu.")
                # Không tin dimension do workbook khai báo, kiểm kích thước thực khi đọc.
                sheet.reset_dimensions()
                rows = []
                for line, cells in enumerate(sheet.iter_rows(), 1):
                    if line > MAX_ROWS + 1 or len(cells) > len(HEADERS[name]):
                        raise ValueError(f"{name}: vượt số dòng/cột của mẫu.")
                    if any(cell.data_type == "f" for cell in cells):
                        raise ValueError(f"{name}, dòng {line}: hãy thay công thức bằng giá trị tĩnh.")
                    rows.append([cell.value for cell in cells] + [None] * (len(HEADERS[name]) - len(cells)))
                tables[name] = _table(name, rows)
        except (ParseError, KeyError, TypeError, BadZipFile) as exc:
            raise ValueError("Tệp XLSX có nội dung bảng lỗi, hãy tạo lại theo mẫu.") from exc
        finally:
            workbook.close()
    else:
        raise ValueError("Chỉ hỗ trợ CSV UTF-8 hoặc workbook .xlsx.")
    if sum(map(len, tables.values())) > MAX_ROWS:
        raise ValueError(f"Một lô chỉ được có tối đa {MAX_ROWS} dòng dữ liệu trên tất cả bảng.")
    if not any(tables.values()):
        raise ValueError("Tệp chỉ có header hoặc không có bản ghi để nhập.")
    return tables


def integer(value, label):
    if not re.fullmatch(r"-?\d+", value):
        raise ValueError(f"{label} phải là số nguyên.")
    return int(value)


def boolean(value, label):
    if value.casefold() not in {"true", "false"}:
        raise ValueError(f"{label} chỉ nhận true hoặc false.")
    return value.casefold() == "true"
