"""Hồ sơ dùng chung được lưu trong cùng giao dịch với đơn đăng ký."""
from copy import deepcopy
from uuid import uuid4

from services.base import text


def apply_profile(state, order, customer_id, save_profile):
    if type(save_profile) is not bool:
        raise ValueError("Lựa chọn lưu hồ sơ không hợp lệ.")
    customers = state.get("customers", {})
    profile = None
    if customer_id is not None:
        text(customer_id, "Mã hồ sơ")
        profile = customers.get(customer_id)
        if profile is None:
            raise ValueError("Hồ sơ khách đã chọn không tồn tại.")
    known = {p["id"]: p for p in profile["passengers"]} if profile else {}
    for person in order["passengers"]:
        identifier = person.get("profile_id")
        if identifier is not None and identifier not in known:
            raise ValueError("Hành khách đã chọn không thuộc hồ sơ liên hệ.")
    if save_profile:
        if profile is None:
            customer_id = uuid4().hex
            profile = {"id": customer_id, "passengers": []}
            state.setdefault("customers", {})[customer_id] = profile
        profile.update({k: order["contact"][k] for k in ("name", "email", "phone")})
        for person in order["passengers"]:
            identifier = person.get("profile_id")
            if identifier is None:
                identifier = person["profile_id"] = uuid4().hex
                saved = {"id": identifier}
                profile["passengers"].append(saved)
            else:
                saved = known[identifier]
            saved.update(name=person["name"], birth_date=person["birth_date"])
    if customer_id:
        order["customer_id"] = customer_id


def find_profiles(state, query):
    term = query.strip().casefold()
    return [deepcopy(row) for row in state.get("customers", {}).values()
            if term in row["name"].casefold() or term in row["phone"]]
