"""Tour catalog lifecycle and read operations."""

from copy import deepcopy

from services.base import ServiceBase, text, number
from services.itinerary import LichTrinhService


class CatalogService(LichTrinhService):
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
            state["tours"][code] = record
            if not active:
                for dep in state["departures"].values():
                    if dep["tour_code"] == code and dep["status"] == "open":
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
