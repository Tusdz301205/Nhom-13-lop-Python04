"""Kiểm tra cấu trúc file nghiệp vụ trước khi chuyển các bản ghi cho ứng dụng."""
from datetime import date, datetime, time


def fields(record, location, **types):
    if not isinstance(record, dict):
        raise ValueError(f"{location} phải là một bản ghi.")
    for key, kind in types.items():
        if type(record.get(key)) is not kind:
            raise ValueError(f"Trường {location}.{key} thiếu hoặc sai kiểu.")


def validate_tour(tour, key):
    fields(tour, key, code=str, name=str, destination=str, days=int, active=bool,
           itinerary=list, services=list, price_bands=list)
    for band in tour["price_bands"]:
        fields(band, key + ".price_bands", min_age=int, max_age=int, price=int)
    for item in tour["services"]:
        fields(item, key + ".services", code=str, name=str, price=int, unit=str)
    for day in tour["itinerary"]:
        fields(day, key + ".itinerary", day=int, activities=list)
        for item in day["activities"]:
            fields(item, key + ".activities", start=str, end=str, place=str, description=str)
            time.fromisoformat(item["start"])
            time.fromisoformat(item["end"])


def validate_travel_data(data):
    for key, tour in data["tours"].items():
        validate_tour(tour, key)
    for key, dep in data["departures"].items():
        fields(dep, key, starts_at=str, capacity=int, status=str, locked=bool,
               fixed_cost=int, per_person_cost=int)
        if dep["capacity"] <= 0 or dep["status"] not in {"closed", "open", "cancelled"}:
            raise ValueError(f"Sức chứa hoặc trạng thái của đợt {key} không hợp lệ.")
        if datetime.fromisoformat(dep["starts_at"]).tzinfo is not None:
            raise ValueError(f"Ngày khởi hành của {key} cần dùng giờ địa phương.")
        if dep["locked"] or dep.get("snapshot") is not None:
            validate_tour(dep.get("snapshot"), key + ".snapshot")
    for key, order in data["bookings"].items():
        fields(order, key, passengers=list, services=list, total=int, status=str, contact=dict, history=list)
        fields(order["contact"], key + ".contact", name=str, email=str, phone=str)
        if not order["passengers"] or order["status"] not in {"confirmed", "cancelled"}:
            raise ValueError(f"Đơn {key} thiếu hành khách hoặc sai trạng thái.")
        for person in order["passengers"]:
            fields(person, key + ".passengers", name=str, birth_date=str, age=int, price=int)
            date.fromisoformat(person["birth_date"])
        for item in order["services"]:
            fields(item, key + ".services", code=str, name=str, price=int, unit=str, quantity=int, total=int)
