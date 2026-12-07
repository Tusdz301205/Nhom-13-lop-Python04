"""Tour catalog lifecycle and read operations."""

from copy import deepcopy
from unicodedata import normalize
from models.diem_den import DiemDen

from services.base import ServiceBase, text, number
from services.itinerary import LichTrinhService


def _normalized(value):
    return normalize("NFC", " ".join(value.split()).casefold())


class CatalogService(LichTrinhService):
    def list_destinations(self, query=""):
        self.session.require("Admin", "User")
        rows = self.store.read().get("destinations", {}).values()
        return sorted((deepcopy(row) for row in rows if any(
            _normalized(query) in _normalized(row[k]) for k in ("code", "name", "province"))),
            key=lambda row: _normalized(row["name"]))

    def save_destination(self, code, name, province, description="", *, existing=False):
        place = DiemDen(code, name, province, description)
        code = place.ma_diem_den
        record = dict(code=code, name=" ".join(place.ten_diem_den.split()),
                      province=place.tinh_thanh, description=place.mo_ta)

        def save(state):
            places = state.setdefault("destinations", {})
            if existing and code not in places:
                raise ValueError("Điểm đến không còn tồn tại.")
            for key, row in places.items():
                if existing and key == code:
                    continue
                if _normalized(key) == _normalized(code) or _normalized(row["name"]) == _normalized(record["name"]):
                    raise ValueError("Mã hoặc tên điểm đến đã tồn tại.")
            places[code] = record
            for tour in state["tours"].values():
                if tour.get("destination_id") == code:
                    tour["destination"] = record["name"]
            return deepcopy(record)

        return self._change(save, True)

    def delete_destination(self, code):
        def delete(state):
            place = state["destinations"][code]
            for tour in state["tours"].values():
                if tour.get("destination_id") == code or _normalized(tour["destination"]) == _normalized(place["name"]):
                    raise ValueError("Điểm đến đang được Tour sử dụng · " + tour["code"])
            del state["destinations"][code]

        self._change(delete, True)

    def save_tour(
        self,
        code,
        name,
        destination,
        days,
        price_bands,
        itinerary,
        services=None,
        active=False,
        _create=False,
        destination_id=None,
    ):
        services = services or []
        try:
            self._validate_tour(code, name, destination, days, price_bands, itinerary, services, active)
        except (KeyError, TypeError, AttributeError) as exc:
            raise ValueError("Cấu trúc lịch trình, bảng giá hoặc dịch vụ không hợp lệ.") from exc
        record = dict(
            code=code,
            name=name,
            destination=destination,
            days=days,
            price_bands=deepcopy(price_bands),
            itinerary=deepcopy(itinerary),
            services=deepcopy(services),
            active=bool(active),
        )

        def operation(state):
            if _create and code in state["tours"]:
                raise ValueError("Mã tour đã tồn tại.")
            if destination_id is not None:
                place = state.get("destinations", {}).get(destination_id)
                if not place or _normalized(place["name"]) != _normalized(destination):
                    raise ValueError("Điểm đến đã thay đổi. Hãy chọn lại.")
                record.update(destination_id=destination_id, destination=place["name"])
            state["tours"][code] = record
            if not active:
                for dep in state["departures"].values():
                    if dep["tour_code"] == code and dep["status"] == "open":
                        self._log_departure(dep, "sales", {"status": "open"}, {"status": "closed"},
                                            "Tour ngừng kinh doanh")
                        dep["status"] = "closed"
            return deepcopy(record)

        return self._change(operation, True)

    def create_tour(self, *args, **kwargs):
        return self.save_tour(*args, **kwargs, _create=True)

    def set_tour_active(self, code, active):
        def operation(state):
            tour = state["tours"][code]
            self._validate_tour(
                tour["code"],
                tour["name"],
                tour["destination"],
                tour["days"],
                tour["price_bands"],
                tour["itinerary"],
                tour["services"],
                active,
            )
            tour["active"] = bool(active)
            if not active:
                for dep in state["departures"].values():
                    if dep["tour_code"] == code and dep["status"] == "open":
                        self._log_departure(dep, "sales", {"status": "open"}, {"status": "closed"},
                                            "Tour ngừng kinh doanh")
                        dep["status"] = "closed"

        return self._change(operation, True)

    def delete_tour(self, code):
        def operation(state):
            if any(d["tour_code"] == code for d in state["departures"].values()):
                raise ValueError("Tour có đợt khởi hành. Hãy ngừng kinh doanh.")
            del state["tours"][code]

        return self._change(operation, True)

    def list_tours(self):
        self.session.require("Admin", "User")
        return list(self.store.read()["tours"].values())
