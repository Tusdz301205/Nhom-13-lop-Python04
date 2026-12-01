"""Booking quotes, registration, amendments and cancellation workflows."""

from copy import deepcopy
from datetime import date, datetime
import re
from repositories import DomainMapper
from models.yeu_cau_huy import YeuCauHuy
from models.dat_tour import DatTour

from services.base import ServiceBase, text


class DatTourService(ServiceBase):
    def book(self, code, departure_code, contact, passengers, service_codes=None, expected_quote=None):
        text(code, "Mã đơn")
        text(contact.get("name"), "Người liên hệ")
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", contact.get("email", "")):
            raise ValueError("Email không hợp lệ.")
        if not re.fullmatch(r"(?:0[35789]\d{8}|\+84[35789]\d{8})", contact.get("phone", "")):
            raise ValueError("Số điện thoại không hợp lệ.")
        if not isinstance(passengers, list) or not passengers:
            raise ValueError("Đơn phải có ít nhất một hành khách.")
        selected = service_codes or []
        if len(set(selected)) != len(selected):
            raise ValueError("Dịch vụ bị chọn trùng.")

        def operation(state):
            if code in state["bookings"]:
                raise ValueError("Mã đơn đã tồn tại.")
            dep = state["departures"][departure_code]
            self._future(dep)
            standard = state["tours"][dep["tour_code"]]
            if not standard["active"] or dep["status"] != "open":
                raise ValueError("Tour hoặc đợt chưa mở bán.")
            departure_domain = DomainMapper.departure(dep, dep["snapshot"] or standard)
            if not departure_domain.co_du_cho(len(passengers), self._occupied(state, departure_code)):
                raise ValueError("Không đủ chỗ.")
            snapshot = self._snapshot(dep, standard)
            quote = self._quote(dep, snapshot, passengers, selected, code)
            if expected_quote is not None and quote != expected_quote:
                raise ValueError("Bảng tính giá đã thay đổi. Hãy xem trước và xác nhận lại.")
            priced, service_lines = quote["passengers"], quote["services"]
            record = dict(
                code=code,
                departure_code=departure_code,
                contact=deepcopy(contact),
                passengers=priced,
                services=service_lines,
                status="confirmed",
                cancel_request=None,
                history=[],
                created_at=self.now().isoformat(),
                created_by=getattr(self.session, "username", None),
                total=quote["total"],
            )
            state["bookings"][code] = record
            dep["snapshot"] = snapshot
            dep["locked"] = True
            return deepcopy(record)

        return self._change(operation)

    def request_cancel(self, booking_code, reason):
        text(reason, "Lý do")

        def operation(state):
            booking = state["bookings"][booking_code]
            self._future(state["departures"][booking["departure_code"]])
            if booking["status"] != "confirmed" or booking["cancel_request"] is not None:
                raise ValueError("Đơn sai trạng thái hoặc đã có yêu cầu hủy.")
            request = YeuCauHuy(booking_code + "-YC", booking_code, reason, self.now())
            booking["cancel_request"] = request.ly_do
            booking["cancel_requested_at"] = request.thoi_diem_yeu_cau.isoformat()

        return self._change(operation)

    def resolve_cancel(self, booking_code, approve, reason):
        text(reason, "Lý do xử lý")

        def operation(state):
            booking = state["bookings"][booking_code]
            self._future(state["departures"][booking["departure_code"]])
            if booking["status"] != "confirmed" or booking["cancel_request"] is None:
                raise ValueError("Đơn chưa có yêu cầu chờ duyệt.")
            actor = getattr(self.session, "username", None)
            if booking.get("cancel_requested_at") and actor:
                request = YeuCauHuy(
                    booking_code + "-YC",
                    booking_code,
                    booking["cancel_request"],
                    datetime.fromisoformat(booking["cancel_requested_at"]),
                )
                if approve:
                    request.chap_nhan(actor, self.now())
                else:
                    request.tu_choi(actor, self.now(), reason)
            booking["history"].append(
                dict(
                    action="cancel_approved" if approve else "cancel_rejected",
                    reason=reason,
                    actor=actor,
                    request=booking["cancel_request"],
                    at=self.now().isoformat(),
                )
            )
            booking["cancel_request"] = None
            if approve:
                domain = DomainMapper.booking(booking)
                domain.chuyen_trang_thai(DatTour.DA_HUY)
                booking["status"] = "cancelled"

        return self._change(operation, True)

    def cancel_departure(self, code, reason):
        text(reason, "Lý do")

        def operation(state):
            dep = state["departures"][code]
            self._future(dep)
            dep["status"] = "cancelled"
            for booking in state["bookings"].values():
                if booking["departure_code"] == code and booking["status"] == "confirmed":
                    domain = DomainMapper.booking(booking)
                    domain.chuyen_trang_thai(DatTour.DA_HUY)
                    booking["status"] = "cancelled"
                    booking["cancel_request"] = None
                    booking["history"].append(
                        dict(
                            action="departure_cancelled",
                            reason=reason,
                            actor=getattr(self.session, "username", None),
                            at=self.now().isoformat(),
                        )
                    )

        return self._change(operation, True)

    def list_bookings(self):
        self.session.require("Admin", "User")
        return list(self.store.read()["bookings"].values())

    def amend_booking(
        self,
        code,
        add_passengers=None,
        add_service_codes=None,
        remove_passenger_indices=None,
        remove_service_codes=None,
        reason="",
    ):
        """Supplement before departure. Reductions require Admin and an audit reason.

        Passenger indices are zero-based within the current booking. Pending
        cancellation prevents amendments until an Admin resolves the request.
        """
        additions = add_passengers or []
        new_services = add_service_codes or []
        removals = remove_passenger_indices or []
        removed_services = remove_service_codes or []
        reducing = bool(removals or removed_services)
        if reducing:
            text(reason, "Lý do giảm khách/dịch vụ")
        if len(set(removals)) != len(removals) or len(set(new_services)) != len(new_services):
            raise ValueError("Danh sách thay đổi có giá trị trùng.")
        if not (additions or new_services or reducing):
            raise ValueError("Chưa có thay đổi.")

        def operation(state):
            booking = state["bookings"][code]
            dep = state["departures"][booking["departure_code"]]
            self._future(dep)
            if booking["status"] != "confirmed" or booking["cancel_request"] is not None:
                raise ValueError("Đơn đã hủy hoặc đang chờ duyệt hủy.")
            if additions or new_services:
                if dep["status"] != "open" or not state["tours"][dep["tour_code"]]["active"]:
                    raise ValueError("Tour hoặc đợt chưa mở bán để bổ sung.")
            if any(type(i) is not int or i < 0 or i >= len(booking["passengers"]) for i in removals):
                raise ValueError("Vị trí hành khách cần giảm không hợp lệ.")
            people = [deepcopy(p) for i, p in enumerate(booking["passengers"]) if i not in removals]
            selected = [item["code"] for item in booking["services"]]
            if any(c not in selected for c in removed_services):
                raise ValueError("Dịch vụ cần giảm chưa có trong đơn.")
            if any(c in selected or c in removed_services for c in new_services):
                raise ValueError("Dịch vụ bổ sung trùng hoặc mâu thuẫn.")
            selected = [c for c in selected if c not in removed_services] + new_services
            quote = self._quote(dep, dep["snapshot"], people + additions, selected, code)
            people = quote["passengers"]
            occupied = self._occupied(state, dep["code"]) - len(booking["passengers"]) + len(people)
            if occupied > dep["capacity"]:
                raise ValueError("Không đủ chỗ khi bổ sung khách.")
            current = {item["code"]: item for item in quote["services"]}
            previous_passengers = deepcopy(booking["passengers"])
            previous_services = deepcopy(booking["services"])
            previous_total = booking["total"]
            booking["passengers"] = people
            booking["services"] = list(current.values())
            booking["total"] = DomainMapper.total(booking)
            booking["history"].append(
                dict(
                    action="amended",
                    reason=reason,
                    actor=getattr(self.session, "username", None),
                    at=self.now().isoformat(),
                    previous_passengers=previous_passengers,
                    previous_services=previous_services,
                    previous_total=previous_total,
                )
            )
            return deepcopy(booking)

        return self._change(operation, reducing)

    def _quote(self, dep, snapshot, passengers, selected, booking_code="PREVIEW"):
        if not isinstance(passengers, list) or not passengers:
            raise ValueError("Cần ít nhất một hành khách để tính giá.")
        if len(selected) != len(set(selected)):
            raise ValueError("Dịch vụ bị chọn trùng.")
        on = datetime.fromisoformat(dep["starts_at"]).date()
        priced = []
        try:
            for index, person in enumerate(passengers):
                domain = DomainMapper.passenger(person, booking_code, index)
                birth = date.fromisoformat(person["birth_date"])
                age = on.year - birth.year - ((on.month, on.day) < (birth.month, birth.day))
                band = next(
                    (b for b in snapshot["price_bands"] if b["min_age"] <= age <= b["max_age"]), None
                )
                if birth > self.now().date() or band is None:
                    raise ValueError("Ngày sinh hoặc nhóm tuổi chưa có giá hợp lệ.")
                priced.append(
                    dict(name=domain.ho_ten, birth_date=birth.isoformat(), age=age, price=band["price"])
                )
            services = {s["code"]: s for s in snapshot["services"]}
            if any(c not in services for c in selected):
                raise ValueError("Dịch vụ không áp dụng cho đợt.")
            lines = []
            for code in selected:
                item = deepcopy(services[code])
                domain = DomainMapper.service(item)
                item["price"] = int(domain.don_gia)
                item["quantity"] = len(priced) if item["unit"] == "person" else 1
                item["total"] = int(DomainMapper.service_line(item, booking_code).tinh_thanh_tien())
                lines.append(item)
        except (KeyError, TypeError, AttributeError) as exc:
            raise ValueError("Thông tin hành khách hoặc dịch vụ không hợp lệ.") from exc
        record = dict(
            code=booking_code,
            departure_code=dep["code"],
            status="confirmed",
            passengers=priced,
            services=lines,
        )
        total = DomainMapper.total(record)
        return dict(
            passengers=priced,
            services=lines,
            ticket_total=sum(p["price"] for p in priced),
            services_total=sum(s["total"] for s in lines),
            total=total,
        )

    def quote(self, departure_code, passengers, service_codes=None):
        self.session.require("Admin", "User")
        state = self.store.read()
        try:
            dep = state["departures"][departure_code]
            self._future(dep)
            tour = state["tours"][dep["tour_code"]]
            if not tour["active"] or dep["status"] != "open":
                raise ValueError("Tour hoặc đợt chưa mở bán.")
            domain = DomainMapper.departure(dep, dep["snapshot"] or tour)
            if not domain.co_du_cho(len(passengers), self._occupied(state, departure_code)):
                raise ValueError("Không đủ chỗ.")
            return self._quote(dep, self._snapshot(dep, tour), passengers, service_codes or [])
        except KeyError as exc:
            raise ValueError("Đợt hoặc tour không tồn tại.") from exc
