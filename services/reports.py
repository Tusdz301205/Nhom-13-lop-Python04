"""Search departures and summarize expected revenue and occupancy."""

from copy import deepcopy
from datetime import date, datetime
import calendar
import random

from services.base import ServiceBase, text, number
from services.capacity import departure_state

# Chỉ tính điểm các sở thích đã nhập. Mỗi sở thích có trọng số bằng nhau.
PREFERENCE_WEIGHTS = {"budget": 1, "destination": 1, "days": 1}


class BaoCaoService(ServiceBase):
    def departure_month(self, year: int, month: int) -> dict:
        """Lấy lịch tháng từ đợt hiện có, giữ cả đợt đã đóng hoặc đã hủy."""
        self.session.require("Admin", "User")
        number(year, "Năm", True)
        number(month, "Tháng", True)
        try:
            first = date(year, month, 1)
        except ValueError:
            raise ValueError("Tháng hoặc năm không hợp lệ.") from None
        grouped = {}
        for row in self.search():
            start = datetime.fromisoformat(row["starts_at"])
            if start.year != first.year or start.month != first.month:
                continue
            grouped.setdefault(start.date().isoformat(), []).append(
                dict(row, calendar_status=row["operational_label"]))
        return dict(year=year, month=month, weeks=calendar.monthcalendar(year, month), days=grouped)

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
                    tour_active=state["tours"][dep["tour_code"]]["active"],
                    days=tour["days"],
                    destination=tour["destination"],
                    remaining=dep["capacity"] - self._occupied(state, dep["code"]),
                    price=price,
                    services=self._snapshot(dep, tour)["services"],
                )
            )
        for row in results:
            row.update(departure_state(row, self.now()))
        return sorted(results, key=lambda d: (d["starts_at"], d["code"]))

    def available_departures(self, passengers: int = 1) -> list:
        """Chỉ trả chuyến còn nhận đủ số khách yêu cầu tại thời điểm tra cứu."""
        number(passengers, "Số hành khách", True)
        return [row for row in self.search() if row["bookable"] and row["remaining"] >= passengers]

    def random_suggestion(self, kind: str, rng=None) -> dict | None:
        self.session.require("Admin", "User")
        if kind == "departure":
            rows = self.available_departures()
        elif kind == "destination":
            places = self.store.read().get("destinations", {})
            rows = [places[code] for code in sorted(places)]
        else:
            raise ValueError("Chọn điểm đến tham khảo hoặc chuyến còn chỗ.")
        return (rng or random).choice(rows) if rows else None

    def recommend(self, passengers: int, *, budget=None, day="", destination="", days=None) -> list:
        """Lọc theo chỗ/ngày, xếp điểm sở thích và giữ đợt tốt nhất của mỗi Tour."""
        self.session.require("Admin", "User")
        if budget is not None:
            number(budget, "Ngân sách đoàn")
        if days is not None:
            number(days, "Số ngày", True)
        if day:
            try:
                day = date.fromisoformat(day).isoformat()
            except ValueError:
                raise ValueError("Nhập ngày mong muốn theo dạng YYYY-MM-DD.") from None
        destination = destination.strip().casefold()
        candidates = []
        for row in self.available_departures(passengers):
            if day and row["starts_at"][:10] != day:
                continue
            estimate = row["price"] * passengers if row["price"] is not None else None
            scores = {}
            reasons = [f"Còn {row['remaining']} chỗ"]
            if day:
                reasons.append("đúng ngày yêu cầu")
            if budget is not None:
                if estimate is None:
                    scores["budget"] = 0
                    reasons.append("chưa đủ giá để so ngân sách")
                elif estimate <= budget:
                    scores["budget"] = 1
                    reasons.append("trong ngân sách")
                else:
                    scores["budget"] = budget / estimate
                    reasons.append("vượt ngân sách")
            if destination:
                matched = destination in row["destination"].casefold()
                scores["destination"] = int(matched)
                reasons.append("đúng điểm đến" if matched else "khác điểm đến")
            if days is not None:
                scores["days"] = min(days, row["days"]) / max(days, row["days"])
                reasons.append(f"thời lượng {row['days']}/{days} ngày mong muốn")
            weights = sum(PREFERENCE_WEIGHTS[key] for key in scores)
            score = sum(value * PREFERENCE_WEIGHTS[key] for key, value in scores.items())
            rank = round(100 * score / weights, 1) if weights else 100
            candidates.append(dict(row, score=rank, estimate=estimate, reason=", ".join(reasons)))
        candidates.sort(key=lambda r: (-r["score"], r["starts_at"], r["code"]))
        best = {}
        for row in candidates:
            best.setdefault(row["tour_code"], row)
        return list(best.values())[:5]

    def statistics(self, month="", day=""):
        self.session.require("Admin")
        if month:
            month = datetime.strptime(month, "%Y-%m").strftime("%Y-%m")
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
            rows.append(self._financial_row(state, dep))
        return rows

    def _financial_row(self, state, dep):
        count = self._occupied(state, dep["code"])
        revenue = sum(b["total"] for b in state["bookings"].values()
                      if b["departure_code"] == dep["code"] and b["status"] == "confirmed")
        return dict(code=dep["code"], passengers=count, capacity=dep["capacity"],
                    occupancy=count / dep["capacity"], revenue=revenue,
                    cost=dep["fixed_cost"] + dep["per_person_cost"] * count)

    def finances(self, code: str, assumed_fare: int | None = None) -> dict:
        """Giữ nguyên doanh thu hiện tại; khách mới giả định mua một vé, không mua dịch vụ."""
        self.session.require("Admin")
        state = self.store.read()
        dep = state["departures"].get(code)
        if dep is None or dep["status"] == "cancelled":
            raise ValueError("Chọn một đợt còn hiệu lực để phân tích.")
        row = self._financial_row(state, dep)
        if assumed_fare is None:
            tour = dep["snapshot"] or state["tours"][dep["tour_code"]]
            try:
                assumed_fare = self._adult_price(tour["price_bands"])
            except ValueError:
                pass  # Tour nháp có thể chưa có giá người lớn.
        else:
            number(assumed_fare, "Giá vé giả định")
        variable = dep["per_person_cost"]
        profit = row["revenue"] - row["cost"]
        needed = None
        if profit >= 0:
            needed, outcome = 0, "Đã đạt hòa vốn"
        elif assumed_fare is None:
            outcome = "Chưa có giá vé giả định"
        elif assumed_fare <= variable:
            outcome = "Giá vé bổ sung không vượt biến phí mỗi khách"
        else:
            contribution = assumed_fare - variable
            # Làm tròn lên bằng số nguyên để đủ bù khoản lỗ còn lại.
            required = (-profit + contribution - 1) // contribution
            if required > row["capacity"] - row["passengers"]:
                outcome = "Không thể hòa vốn trong sức chứa"
            else:
                needed, outcome = required, "Có thể hòa vốn trong sức chứa"
        return dict(row, fixed_cost=dep["fixed_cost"], variable_cost=variable * row["passengers"],
                    unit_cost=variable, profit=profit, margin=profit / row["revenue"] if row["revenue"] else None,
                    assumed_fare=assumed_fare, additional=needed, outcome=outcome,
                    break_even_count=row["passengers"] + needed if needed is not None else None)
