"""Search departures and summarize expected revenue and occupancy."""

from copy import deepcopy
from datetime import date, datetime

from services.base import ServiceBase, text, number


class BaoCaoService(ServiceBase):
    def search(self, day="", destination="", min_price=0, max_price=None):
        # Search uses the explicitly configured adult fare, excluding extras.
        self.session.require("Admin", "User")
        number(min_price, "Giá tối thiểu")
        if max_price is not None:
            number(max_price, "Giá tối đa")
            if max_price < min_price:
                raise ValueError("Khoảng giá không hợp lệ.")
        if day:
            date.fromisoformat(day)
        state = self.store.read()
        results = []
        for dep in state["departures"].values():
            tour = dep["snapshot"] or state["tours"][dep["tour_code"]]
            try:
                price = self._adult_price(tour["price_bands"])
            except ValueError:
                price = None
            if day and dep["starts_at"][:10] != day:
                continue
            if destination.casefold() not in tour["destination"].casefold():
                continue
            if price is None:
                if min_price > 0 or max_price is not None:
                    continue
            elif price < min_price or (max_price is not None and price > max_price):
                continue
            results.append(
                dict(
                    deepcopy(dep),
                    tour_name=tour["name"],
                    destination=tour["destination"],
                    remaining=dep["capacity"] - self._occupied(state, dep["code"]),
                    price=price,
                    services=self._snapshot(dep, tour)["services"],
                )
            )
        return sorted(results, key=lambda d: (d["starts_at"], d["code"]))

    def statistics(self, month="", day=""):
        self.session.require("Admin")
        if month:
            datetime.strptime(month, "%Y-%m")
        if day:
            date.fromisoformat(day)
        state = self.store.read()
        rows = []
        for dep in state["departures"].values():
            if (
                dep["status"] == "cancelled"
                or not dep["starts_at"].startswith(month)
                or (day and dep["starts_at"][:10] != day)
            ):
                continue
            count = self._occupied(state, dep["code"])
            revenue = sum(
                b["total"]
                for b in state["bookings"].values()
                if b["departure_code"] == dep["code"] and b["status"] == "confirmed"
            )
            rows.append(
                dict(
                    code=dep["code"],
                    passengers=count,
                    capacity=dep["capacity"],
                    occupancy=count / dep["capacity"],
                    revenue=revenue,
                    cost=dep["fixed_cost"] + dep["per_person_cost"] * count,
                )
            )
        return rows
