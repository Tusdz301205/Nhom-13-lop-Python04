"""Kiểm tra cấu trúc file nghiệp vụ trước khi chuyển các bản ghi cho ứng dụng."""
from datetime import date, datetime, time
from models.pricing import fare_for_age
from repositories import DomainMapper


def fields(record, location, **types):
    if not isinstance(record, dict):
        raise ValueError(f"{location} phải là một bản ghi.")
    for key, kind in types.items():
        if type(record.get(key)) is not kind:
            raise ValueError(f"Trường {location}.{key} thiếu hoặc sai kiểu.")


def validate_tour(tour, key):
    fields(tour, key, code=str, name=str, destination=str, days=int, active=bool,
           itinerary=list, services=list, price_bands=list)
    if "destination_id" in tour:
        fields(tour, key, destination_id=str)
        if not tour["destination_id"].strip():
            raise ValueError("Mã điểm đến trống.")
    for band in tour["price_bands"]:
        fields(band, key + ".price_bands", min_age=int, max_age=int, price=int)
        if not 0 <= band["min_age"] <= band["max_age"] or band["price"] < 0:
            raise ValueError(f"{key}.price_bands: tuổi hoặc giá vé không hợp lệ.")
    for item in tour["services"]:
        fields(item, key + ".services", code=str, name=str, price=int, unit=str)
        if item["price"] < 0 or item["unit"] not in {"person", "order"}:
            raise ValueError(f"{key}.services: giá hoặc đơn vị dịch vụ không hợp lệ.")
    for day in tour["itinerary"]:
        fields(day, key + ".itinerary", day=int, activities=list)
        for item in day["activities"]:
            fields(item, key + ".activities", start=str, end=str, place=str, description=str)
            time.fromisoformat(item["start"])
            time.fromisoformat(item["end"])


def validate_travel_data(data):
    settings = data.get("settings", {})
    if settings and set(settings) != {"cancellation"}:
        raise ValueError("Cấu hình hệ thống không hợp lệ.")
    if settings:
        policy = settings["cancellation"]
        fields(policy, "cancellation", enabled=bool, hours=int)
        if policy["hours"] < 0:
            raise ValueError("Ngưỡng giờ không được âm.")
    for key, profile in data.get("customers", {}).items():
        fields(profile, key, id=str, name=str, email=str, phone=str, passengers=list)
        if key != profile["id"] or not key or not all(profile[k].strip() for k in ("name", "email", "phone")):
            raise ValueError("Hồ sơ liên hệ không hợp lệ.")
        seen = set()
        for person in profile["passengers"]:
            fields(person, key, id=str, name=str, birth_date=str)
            date.fromisoformat(person["birth_date"])
            if not person["id"] or not person["name"].strip() or person["id"] in seen:
                raise ValueError("Hồ sơ hành khách không hợp lệ.")
            seen.add(person["id"])
    places = data.get("destinations", {})
    for key, place in places.items():
        fields(place, key, code=str, name=str, province=str, description=str)
        if place["code"] != key or not all(place[k].strip() for k in ("code", "name", "province")):
            raise ValueError("Điểm đến thiếu thông tin hoặc sai mã.")
    for key, tour in data["tours"].items():
        validate_tour(tour, key)
        if "destination_id" in tour and places.get(tour["destination_id"], {}).get("name") != tour["destination"]:
            raise ValueError("Tour có liên kết điểm đến không hợp lệ.")
    for key, dep in data["departures"].items():
        fields(dep, key, starts_at=str, capacity=int, status=str, locked=bool,
               fixed_cost=int, per_person_cost=int)
        if dep["capacity"] <= 0 or dep["status"] not in {"closed", "open", "cancelled"}:
            raise ValueError(f"Sức chứa hoặc trạng thái của đợt {key} không hợp lệ.")
        if datetime.fromisoformat(dep["starts_at"]).tzinfo is not None:
            raise ValueError(f"Ngày khởi hành của {key} cần dùng giờ địa phương.")
        if "history" in dep:
            fields(dep, key, history=list)
            for event in dep["history"]:
                fields(event, key, action=str, actor=str, at=str, code=str, before=dict, after=dict, reason=str)
                datetime.fromisoformat(event["at"])
                if event["code"] != key or not event["actor"].strip():
                    raise ValueError("Nhật ký đợt sai mã hoặc thiếu người thao tác.")
                if "orders" in event:
                    fields(event, key, orders=list)
                    if not all(isinstance(code, str) for code in event["orders"]):
                        raise ValueError("Danh sách đơn bị ảnh hưởng không hợp lệ.")
                for side in ("before", "after"):
                    for name, value in event[side].items():
                        if name == "starts_at":
                            fields(event[side], key, starts_at=str)
                            datetime.fromisoformat(value)
                        elif name in ("capacity", "fixed_cost", "per_person_cost"):
                            fields(event[side], key, **{name: int})
                        elif name in ("status", "tour_code"):
                            fields(event[side], key, **{name: str})
                        else:
                            raise ValueError("Thuộc tính nhật ký đợt không hợp lệ.")
        if dep["locked"] or dep.get("snapshot") is not None:
            if dep.get("snapshot") is None:
                raise ValueError(f"Đợt {key} đã khóa nhưng thiếu snapshot giá và lịch trình.")
            validate_tour(dep.get("snapshot"), key + ".snapshot")
    occupied = {}
    for key, order in data["bookings"].items():
        if "customer_id" in order:
            fields(order, key, customer_id=str)
            if not order["customer_id"].strip():
                raise ValueError("Mã khách hàng trống.")
        version = order.get("version", 0)
        if type(version) is not int or version < 0:
            raise ValueError(f"Phiên bản đơn {key} không hợp lệ.")
        fields(order, key, passengers=list, services=list, total=int, status=str, contact=dict, history=list)
        fields(order["contact"], key + ".contact", name=str, email=str, phone=str)
        if not order["passengers"] or order["status"] not in {"confirmed", "cancelled"}:
            raise ValueError(f"Đơn {key} thiếu hành khách hoặc sai trạng thái.")
        ids = set()
        for person in order["passengers"]:
            fields(person, key + ".passengers", name=str, birth_date=str, age=int, price=int)
            date.fromisoformat(person["birth_date"])
            if "passenger_id" in person:
                fields(person, key, passenger_id=str)
                pid = person["passenger_id"]
                if not pid.strip() or pid in ids:
                    raise ValueError("Mã hành khách trống hoặc bị trùng.")
                ids.add(pid)
            for field, kind in (("representative", bool), ("profile_id", str)):
                if field in person:
                    fields(person, key, **{field: kind})
        if sum(p.get("representative", False) for p in order["passengers"]) > 1:
            raise ValueError("Đơn có nhiều người đại diện.")
        for event in order["history"]:
            fields(event, key, action=str)
            if "at" in event:
                fields(event, key, at=str)
                datetime.fromisoformat(event["at"])
            if "code" in event and event["code"] != key:
                raise ValueError("Lịch sử không thuộc đơn hiện tại.")
            for side in ("before", "after"):
                if side in event:
                    if isinstance(event[side], dict):
                        fields(event[side], key, count=int, total=int)
                    elif event[side] not in ("confirmed", "cancelled"):
                        raise ValueError("Trạng thái lịch sử không hợp lệ.")
            if isinstance(event.get("request"), dict):
                validate_reduction(event["request"], key)
        if order.get("cancel_requested_at") is not None:
            fields(order, key, cancel_requested_at=str)
            datetime.fromisoformat(order["cancel_requested_at"])
        request = order.get("reduction_request")
        if request is not None:
            if order.get("cancel_request") or order["status"] != "confirmed":
                raise ValueError("Trạng thái đơn không phù hợp với yêu cầu giảm khách.")
            validate_reduction(request, key)
        for item in order["services"]:
            fields(item, key + ".services", code=str, name=str, price=int, unit=str, quantity=int, total=int)
        validate_booking_amounts(order, data["departures"][order["departure_code"]], key)
        if order["status"] == "confirmed":
            code = order["departure_code"]
            occupied[code] = occupied.get(code, 0) + len(order["passengers"])
    for code, count in occupied.items():
        capacity = data["departures"][code]["capacity"]
        if count > capacity:
            raise ValueError(f"Đợt {code} có {count} hành khách đã xác nhận, vượt sức chứa {capacity}.")


def validate_booking_amounts(order, departure, key):
    """Đối chiếu các dòng tiền với giá đã khóa và công thức của Model."""
    snapshot = departure.get("snapshot")
    if not departure["locked"] or snapshot is None:
        raise ValueError(f"Đơn {key}: đợt có đơn phải có snapshot đã khóa.")
    for index, person in enumerate(order["passengers"]):
        # Age is fixed when each ticket is confirmed. Rescheduling may change
        # the age at departure, while the original ticket keeps its fare.
        if person["price"] != fare_for_age(snapshot["price_bands"], person["age"]):
            raise ValueError(f"Đơn {key}, hành khách {index + 1}: giá vé không khớp snapshot.")
    catalog = {item["code"]: item for item in snapshot["services"]}
    codes = set()
    for item in order["services"]:
        original = catalog.get(item["code"])
        quantity = len(order["passengers"]) if item["unit"] == "person" else 1
        if (item["code"] in codes or original is None
                or item["unit"] not in {"person", "order"}
                or item["price"] < 0 or item["quantity"] != quantity
                or item["price"] != original["price"] or item["unit"] != original["unit"]):
            raise ValueError(f"Đơn {key}, dịch vụ {item['code']}: giá, đơn vị hoặc số lượng không hợp lệ.")
        codes.add(item["code"])
        expected = int(DomainMapper.service_line(item, key).tinh_thanh_tien())
        if item["total"] != expected:
            raise ValueError(f"Đơn {key}, dịch vụ {item['code']}: thành tiền không khớp số lượng và đơn giá.")
    expected = DomainMapper.total(order)
    if order["total"] < 0 or order["total"] != expected:
        raise ValueError(f"Đơn {key}: tổng tiền {order['total']} không khớp tổng các dòng {expected}.")


def validate_reduction(request, key):
    fields(request, key, ids=list, version=int, reason=str, amounts=dict, at=str)
    ids = request["ids"]
    if (not ids or not all(isinstance(i, str) and i.strip() for i in ids)
            or len(set(ids)) != len(ids) or request["version"] < 1 or not request["reason"].strip()):
        raise ValueError("Yêu cầu giảm hành khách không hợp lệ.")
    if request.get("actor") is not None:
        fields(request, key, actor=str)
    datetime.fromisoformat(request["at"])
    amounts = request["amounts"]
    fields(amounts, key, tickets=int, services=int, total=int, remaining=int)
    if (min(amounts["tickets"], amounts["services"]) < 0 or amounts["remaining"] < 1
            or amounts["total"] != amounts["tickets"] + amounts["services"]):
        raise ValueError("Giá trị yêu cầu giảm không hợp lệ.")
