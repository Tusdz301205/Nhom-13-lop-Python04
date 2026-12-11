"""Quyết định hủy và giảm khách trên bản ghi đơn đang được khóa."""
from copy import deepcopy
from datetime import datetime
from uuid import uuid4
from repositories import DomainMapper

from services.base import ServiceBase, advance_version, number, text


def cancel_policy(state):
    return state.get("settings", {}).get("cancellation", {"enabled": False, "hours": 72})


def reduction_amount(order, indices):
    if not indices or len(indices) >= len(order["passengers"]):
        raise ValueError("Chọn một phần hành khách. Muốn hủy toàn đơn, dùng chức năng hủy đơn.")
    if any(type(i) is not int or not 0 <= i < len(order["passengers"]) for i in indices) or len(set(indices)) != len(indices):
        raise ValueError("Danh sách hành khách cần giảm không hợp lệ.")
    tickets = sum(order["passengers"][i]["price"] for i in indices)
    extras = sum(s["price"] * len(indices) for s in order["services"] if s["unit"] == "person")
    return {"tickets": tickets, "services": extras, "total": tickets + extras,
            "remaining": len(order["passengers"]) - len(indices)}


class CancellationService(ServiceBase):
    def get_cancel_policy(self):
        self.session.require("Admin", "User")
        return deepcopy(cancel_policy(self.store.read()))

    def set_cancel_policy(self, enabled, hours):
        if type(enabled) is not bool:
            raise ValueError("Chế độ duyệt không hợp lệ.")
        number(hours, "Số giờ tối thiểu")
        def save(state):
            state.setdefault("settings", {})["cancellation"] = dict(enabled=enabled, hours=hours)
        self._change(save, True)

    def _decision(self, order, action, reason, *, mode="manual", actor=None):
        before = order["status"]
        if action in {"cancel_approved", "direct_cancelled", "departure_cancelled"}:
            order["status"] = "cancelled"
        event = dict(action=action, reason=reason, mode=mode, at=self.now().isoformat(),
                     actor=actor or getattr(self.session, "username", None), code=order["code"],
                     before=before, after=order["status"], request=order.get("cancel_request"),
                     requested_by=order.get("cancel_requested_by"), requested_at=order.get("cancel_requested_at"))
        order["history"].append(event)
        order["cancel_request"] = None
        if order["status"] == "cancelled" and order.get("reduction_request"):
            order["history"].append(dict(action="reduction_invalidated", reason=reason, at=event["at"],
                                         actor=event["actor"], request=deepcopy(order["reduction_request"])))
            order["reduction_request"] = None

    def direct_cancel(self, code, reason, expected_version=None):
        reason = text(reason, "Lý do hủy")
        def cancel(state):
            order = state["bookings"][code]
            advance_version(order, expected_version)
            self._future(state["departures"][order["departure_code"]])
            if order["status"] != "confirmed":
                raise ValueError("Đơn đã hủy.")
            self._decision(order, "direct_cancelled", reason)
        self._change(cancel, True)

    def _expired(self, state):
        return [order for order in state["bookings"].values()
                if (order.get("cancel_request") or order.get("reduction_request"))
                and datetime.fromisoformat(state["departures"][order["departure_code"]]["starts_at"]) <= self.now()]

    def _expire_requests(self, state):
        for order in self._expired(state):
            advance_version(order, order.get("version", 0))
            if order.get("cancel_request"):
                self._decision(order, "cancel_expired", "Đã đến giờ khởi hành.", mode="expiry", actor="SYSTEM")
            if order.get("reduction_request"):
                order["history"].append(dict(action="reduction_invalidated", reason="Đã đến giờ khởi hành.",
                                             actor="SYSTEM", at=self.now().isoformat(), request=order["reduction_request"]))
                order["reduction_request"] = None

    def request_reduction(self, code, indices, reason, expected_version):
        reason = text(reason, "Lý do giảm khách")
        def request(state):
            order = state["bookings"][code]
            advance_version(order, expected_version)
            self._future(state["departures"][order["departure_code"]])
            if order["status"] != "confirmed" or order.get("cancel_request") or order.get("reduction_request"):
                raise ValueError("Đơn đã hủy hoặc có yêu cầu đang chờ.")
            amounts = reduction_amount(order, indices)
            for p in order["passengers"]:
                if "passenger_id" not in p:
                    p["passenger_id"] = uuid4().hex
            order["reduction_request"] = dict(ids=[order["passengers"][i]["passenger_id"] for i in indices],
                                              version=order["version"], reason=reason, amounts=amounts,
                                              actor=getattr(self.session, "username", None), at=self.now().isoformat())
        self._change(request)

    def resolve_reduction(self, code, approve, reason, expected_version):
        reason = text(reason, "Lý do xử lý")
        if type(approve) is not bool:
            raise ValueError("Quyết định giảm khách không hợp lệ.")
        def resolve(state):
            order = state["bookings"][code]
            previous_version = order.get("version", 0)
            advance_version(order, expected_version)
            self._future(state["departures"][order["departure_code"]])
            request = order.get("reduction_request")
            if not request or order["status"] != "confirmed":
                raise ValueError("Không có yêu cầu giảm đang chờ.")
            selected = set(request["ids"])
            indices = [i for i, p in enumerate(order["passengers"]) if p.get("passenger_id") in selected]
            old_total = order["total"]
            old_count = len(order["passengers"])
            if approve:
                if previous_version != request["version"] or len(indices) != len(selected):
                    raise ValueError("Đơn đã thay đổi. Hãy từ chối yêu cầu và lập lại.")
                amounts = reduction_amount(order, indices)
                if amounts != request["amounts"]:
                    raise ValueError("Giá trị đơn đã thay đổi. Hãy từ chối yêu cầu và lập lại.")
                order["passengers"] = [p for i, p in enumerate(order["passengers"]) if i not in indices]
                for line in order["services"]:
                    if line["unit"] == "person":
                        line["quantity"] = len(order["passengers"])
                        line["total"] = int(DomainMapper.service_line(line, code).tinh_thanh_tien())
                order["total"] = DomainMapper.total(order)
            order["history"].append(dict(action="reduction_approved" if approve else "reduction_rejected",
                                         reason=reason, actor=getattr(self.session, "username", None),
                                         at=self.now().isoformat(), request=request, code=code,
                                         before=dict(count=old_count, total=old_total),
                                         after=dict(count=len(order["passengers"]), total=order["total"])))
            order["reduction_request"] = None
        self._change(resolve, True)
