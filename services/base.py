"""Shared transaction, authorization and snapshot operations."""

from datetime import datetime
from copy import deepcopy
from models.pricing import adult_fare


def text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} không được trống.")
    return value.strip()


def number(value, label, positive=False):
    if isinstance(value, bool) or not isinstance(value, int) or value < int(positive):
        raise ValueError(f"{label} phải là số nguyên {'dương' if positive else 'không âm'}.")
    return value


class BookingConflict(ValueError):
    """Phiên bản hiển thị đã cũ, người dùng cần mở lại đơn."""


def advance_version(booking, expected_version=None):
    """Compare the version observed by a caller while the JSON transaction is locked."""
    current = booking.get("version", 0)
    if type(expected_version) is not int or expected_version != current:
        raise BookingConflict("Đơn đã thay đổi. Vui lòng tải lại trước khi tiếp tục.")
    booking["version"] = current + 1


class ServiceBase:
    def __init__(self, store, session, now=None):
        self.store = store
        self.session = session
        self.now = now or datetime.now

    def _change(self, operation, admin=False):
        self.session.require(*(("Admin",) if admin else ("Admin", "User")))
        try:
            return self.store.update(operation)
        except KeyError as exc:
            raise ValueError(f"Mã tham chiếu hoặc trường dữ liệu không tồn tại: {exc.args[0]}") from exc

    def _log_departure(self, dep, action, before, after, reason="", **details):
        if before != after:
            dep.setdefault("history", []).append(dict(
                code=dep["code"], at=self.now().isoformat(), action=action,
                actor=getattr(self.session, "username", None) or "SYSTEM",
                before=before, after=after, reason=reason, **details))

    def _future(self, departure):
        if datetime.fromisoformat(departure["starts_at"]) <= self.now():
            raise ValueError("Đợt đã khởi hành.")
        if departure["status"] == "cancelled":
            raise ValueError("Đợt đã hủy.")

    @staticmethod
    def _occupied(state, code):
        return sum(
            len(b["passengers"])
            for b in state["bookings"].values()
            if b["departure_code"] == code and b["status"] == "confirmed"
        )

    _adult_price = staticmethod(adult_fare)

    @staticmethod
    def _snapshot(dep, tour):
        snapshot = deepcopy(dep["snapshot"] or tour)
        codes = dep.get("service_codes")
        if codes is not None:
            snapshot["services"] = [s for s in snapshot["services"] if s["code"] in codes]
        return snapshot
