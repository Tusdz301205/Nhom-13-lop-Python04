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
            dep["status"] = "open" if domain.co_dang_mo_ban() else "closed"

        return self._change(operation, True)

    def update_capacity(self, code, capacity):
        return self.update_departure_settings(code, capacity)

    def update_departure_settings(self, code, capacity, fixed_cost=None, per_person_cost=None):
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
            domain.cap_nhat_suc_chua(capacity, self._occupied(state, code))
            dep["capacity"] = domain.suc_chua
            if fixed_cost is not None:
                dep["fixed_cost"] = fixed_cost
            if per_person_cost is not None:
                dep["per_person_cost"] = per_person_cost

        return self._change(operation, True)
