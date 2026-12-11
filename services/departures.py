"""Departure creation, sales state and capacity management."""

from copy import deepcopy
from datetime import datetime
from repositories import DomainMapper

from services.base import ServiceBase, text, number


class DotKhoiHanhService(ServiceBase):
    def create_departure(
        self, code, tour_code, starts_at, capacity, fixed_cost=0, per_person_cost=0, service_codes=None
    ):
        text(code, "Mã đợt")
        number(capacity, "Sức chứa", True)
        number(fixed_cost, "Chi phí cố định")
        number(per_person_cost, "Chi phí mỗi khách")
        parsed = datetime.fromisoformat(starts_at)
        if parsed.tzinfo is not None or parsed <= self.now():
            raise ValueError("Thời gian khởi hành phải ở tương lai, theo giờ địa phương.")

        def operation(state):
            if code in state["departures"]:
                raise ValueError("Mã đợt đã tồn tại.")
            if tour_code not in state["tours"]:
                raise ValueError("Tour không tồn tại.")
            catalog = state["tours"][tour_code]["services"]
            if service_codes is not None and (
                len(service_codes) != len(set(service_codes))
                or any(c not in {s["code"] for s in catalog} for c in service_codes)
            ):
                raise ValueError("Dịch vụ áp dụng trùng mã hoặc không tồn tại.")
            record = dict(
                code=code,
                tour_code=tour_code,
                starts_at=parsed.isoformat(),
                capacity=capacity,
                fixed_cost=fixed_cost,
                per_person_cost=per_person_cost,
                status="closed",
                locked=False,
                snapshot=None,
                service_codes=deepcopy(service_codes),
            )
            DomainMapper.departure(record, state["tours"][tour_code])
            self._log_departure(record, "created", {}, {
                k: record[k] for k in ("tour_code", "starts_at", "capacity", "fixed_cost", "per_person_cost", "status")
            })
            state["departures"][code] = record
            return deepcopy(record)

        return self._change(operation, True)

    def set_departure_open(self, code, opened):
        def operation(state):
            dep = state["departures"][code]
            self._future(dep)
            if opened and not state["tours"][dep["tour_code"]]["active"]:
                raise ValueError("Tour đang ngừng kinh doanh.")
            domain = DomainMapper.departure(dep, dep["snapshot"] or state["tours"][dep["tour_code"]])
            if opened and not domain.co_dang_mo_ban():
                domain.mo_ban()
            elif not opened and domain.co_dang_mo_ban():
                domain.dong_mo_ban()
            status = "open" if domain.co_dang_mo_ban() else "closed"
            self._log_departure(dep, "sales", {"status": dep["status"]}, {"status": status})
            dep["status"] = status

        return self._change(operation, True)

    def update_capacity(self, code, capacity, reason=""):
        return self.update_departure_settings(code, capacity, reason=reason)

    def update_departure_settings(self, code, capacity, fixed_cost=None, per_person_cost=None, reason=""):
        number(capacity, "Sức chứa", True)
        if fixed_cost is not None:
            number(fixed_cost, "Chi phí cố định")
        if per_person_cost is not None:
            number(per_person_cost, "Chi phí mỗi khách")

        def operation(state):
            dep = state["departures"][code]
            self._future(dep)
            if capacity < self._occupied(state, code):
                raise ValueError("Sức chứa thấp hơn số khách đã đăng ký.")
            domain = DomainMapper.departure(dep, dep["snapshot"] or state["tours"][dep["tour_code"]])
            if capacity < dep["capacity"]:
                text(reason, "Lý do giảm sức chứa")
            before = {k: dep[k] for k in ("capacity", "fixed_cost", "per_person_cost")}
            domain.cap_nhat_suc_chua(capacity, self._occupied(state, code))
            dep["capacity"] = domain.suc_chua
            if fixed_cost is not None:
                dep["fixed_cost"] = fixed_cost
            if per_person_cost is not None:
                dep["per_person_cost"] = per_person_cost
            self._log_departure(dep, "settings", before, {k: dep[k] for k in before}, reason)

        return self._change(operation, True)

    def reschedule_departure(self, code, starts_at, reason, *, expected_orders=None, expected_start=None):
        reason = text(reason, "Lý do đổi lịch")
        try:
            parsed = datetime.fromisoformat(starts_at)
            if len(starts_at) < 16 or parsed.tzinfo is not None:
                raise ValueError
        except (TypeError, ValueError):
            raise ValueError("Cần ngày và giờ địa phương hợp lệ.") from None

        def change(state):
            dep = state["departures"][code]
            self._future(dep)
            if parsed <= self.now() or parsed == datetime.fromisoformat(dep["starts_at"]):
                raise ValueError("Chọn thời điểm mới khác lịch cũ và ở tương lai.")
            codes = sorted(b["code"] for b in state["bookings"].values()
                           if b["departure_code"] == code and b["status"] == "confirmed")
            if ((expected_orders is not None and sorted(expected_orders) != codes)
                    or (expected_start is not None and expected_start != dep["starts_at"])):
                raise ValueError("Lịch hoặc danh sách đơn đã thay đổi. Hãy mở lại đợt để kiểm tra.")
            self._log_departure(dep, "rescheduled", {"starts_at": dep["starts_at"]},
                                {"starts_at": parsed.isoformat()}, reason, orders=codes)
            dep["starts_at"] = parsed.isoformat()
            return list(codes)

        return self._change(change, True)

    def delete_departure(self, code):
        def delete(state):
            dep = state["departures"][code]
            if dep["status"] == "open":
                raise ValueError("Hãy đóng bán trước khi xóa đợt.")
            if dep["locked"] or dep.get("snapshot") or any(
                    b["departure_code"] == code for b in state["bookings"].values()):
                raise ValueError("Không thể xóa đợt từng có đơn, kể cả đơn đã hủy.")
            del state["departures"][code]

        self._change(delete, True)
