"""Xem trước và nhập nguyên lô qua chính các API kiểm tra danh mục hiện có."""
from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256
import json

from catalog_import import boolean, integer, read_import_tables
from services.base import ServiceBase
from services.catalog import CatalogService


def catalog_revision(state):
    catalog = {key: state.get(key, {}) for key in ("destinations", "tours")}
    return sha256(json.dumps(catalog, sort_keys=True, ensure_ascii=False).encode("utf8")).hexdigest()


@dataclass(frozen=True)
class ImportPreview:
    """Giữ nguyên lô đã xem và revision; GUI đọc bản JSON mới để hiển thị."""
    tables_json: str
    revision: str
    records_json: str
    errors: tuple[str, ...]


class _StagedStore:
    """Cho Service kiểm cả lô trên một bản sao trước khi kho thật được thay."""
    def __init__(self, state):
        self.state = {key: deepcopy(state.get(key, {})) for key in ("tours", "destinations")}
        self.state.update(departures={}, bookings={})

    def read(self):
        return deepcopy(self.state)

    def update(self, operation):
        # Chỉ dùng API tạo mới đã kiểm tra trước khi gán bản ghi. Cả lô là bản sao riêng.
        return operation(self.state)


def stage_tables(tables, state, session, now):
    store = _StagedStore(state)
    service = CatalogService(store, session, now)
    records, errors = [], []
    for row in tables.get("Destinations", []):
        try:
            record = service.save_destination(**{key: row[key] for key in ("code", "name", "province", "description")})
            records.append(dict(table="Destinations", row=row["_row"], record=record))
        except (ValueError, KeyError, TypeError) as exc:
            errors.append(f"Destinations, dòng {row['_row']}: {exc}")
    tours = tables.get("Tours", [])
    codes = [row["code"] for row in tours]
    for name in ("PriceBands", "Itinerary", "Services"):
        for row in tables.get(name, []):
            if row["tour_code"] not in codes:
                errors.append(f"{name}, dòng {row['_row']}: tour_code không nằm trong bảng Tours của lô.")
    for row in tours:
        try:
            code = row["code"]
            bands = []
            for item in tables.get("PriceBands", []):
                if item["tour_code"] == code:
                    try:
                        bands.append(dict(min_age=integer(item["min_age"], "min_age"), max_age=integer(item["max_age"], "max_age"),
                                          price=integer(item["price"], "price"), is_adult=boolean(item["is_adult"], "is_adult")))
                    except ValueError as exc:
                        raise ValueError(f"PriceBands dòng {item['_row']}: {exc}") from exc
            days = {}
            for item in tables.get("Itinerary", []):
                if item["tour_code"] == code:
                    day = integer(item["day"], f"Itinerary dòng {item['_row']}, day")
                    days.setdefault(day, []).append({key: item[key] for key in ("start", "end", "place", "description")})
            services = []
            for item in tables.get("Services", []):
                if item["tour_code"] == code:
                    services.append(dict(code=item["code"], name=item["name"], unit=item["unit"],
                                         price=integer(item["price"], f"Services dòng {item['_row']}, price")))
            destination = store.state.get("destinations", {}).get(row["destination_code"])
            if destination is None:
                raise ValueError("destination_code không có trong danh mục hoặc điểm đến hợp lệ của lô.")
            record = service.create_tour(code=code, name=row["name"], destination=destination["name"],
                    destination_id=row["destination_code"], days=integer(row["days"], "days"),
                    active=boolean(row["active"], "active"), price_bands=bands,
                    itinerary=[dict(day=day, activities=activities) for day, activities in sorted(days.items())], services=services)
            record.pop("expected_revision", None)
            records.append(dict(table="Tours", row=row["_row"], record=record))
        except (ValueError, KeyError, TypeError) as exc:
            errors.append(f"Tours, dòng {row['_row']}: {exc}")
    if not records and not errors:
        errors.append("Không có điểm đến hoặc Tour để nhập.")
    return store.state, records, tuple(errors)


class CatalogImportService(ServiceBase):
    def preview_import(self, path, kind: str) -> ImportPreview:
        """Đọc, kiểm dữ liệu và trả lỗi từng dòng, chưa ghi JSON."""
        self.session.require("Admin")
        tables = read_import_tables(path, kind)
        state = self.store.read()
        _, records, errors = stage_tables(tables, state, self.session, self.now)
        return ImportPreview(json.dumps(tables, ensure_ascii=False), catalog_revision(state),
                             json.dumps(records, ensure_ascii=False, indent=2), errors)

    def commit_import(self, preview: ImportPreview) -> dict:
        """So revision rồi kiểm lại nguyên lô trong cùng giao dịch ghi."""
        self.session.require("Admin")
        if not isinstance(preview, ImportPreview):
            raise ValueError("Cần xem trước lô nhập trước khi xác nhận.")
        if preview.errors:
            raise ValueError("Lô còn lỗi. Hãy sửa tệp và xem trước lại, chưa có bản ghi nào được nhập.")
        tables = json.loads(preview.tables_json)
        def commit(state):
            if catalog_revision(state) != preview.revision:
                raise ValueError("Danh mục đã thay đổi. Hãy xem trước tệp lại trước khi nhập.")
            candidate, records, errors = stage_tables(tables, state, self.session, self.now)
            if errors:
                raise ValueError("\n".join(errors))
            for key in ("tours", "destinations"):
                state[key] = candidate[key]
            return dict(imported=len(records), rejected=0)
        return self._change(commit, True)
