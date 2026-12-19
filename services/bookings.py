"""Booking quotes, registration, amendments and cancellation workflows."""

from copy import deepcopy
from datetime import date, datetime
import re
from uuid import uuid4
from repositories import DomainMapper
from models.yeu_cau_huy import YeuCauHuy
from models.pricing import MIN_REPRESENTATIVE_AGE, AgeBandFarePolicy, ConfirmedFarePolicy, priced_tickets

from services.base import advance_version, text
from services.cancellations import CancellationService, cancel_policy


from services.customer_profiles import apply_profile, find_profiles


class DatTourService(CancellationService):
    def list_customers(self, query=""):
        self.session.require("Admin", "User")
        return find_profiles(self.store.read(), query)


    def book(self, code, departure_code, contact, passengers, service_codes=None, expected_quote=None,
             *, customer_id=None, save_profile=False):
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
                raise ValueError("Chương trình, lịch hoặc bảng tính giá đã thay đổi. Hãy xem trước và xác nhận lại.")
            priced, service_lines = quote["passengers"], quote["services"]
            record = dict(
                code=code,
                departure_code=departure_code,
                contact=deepcopy(contact),
                passengers=priced,
                services=service_lines,
                version=1,
                status="confirmed",
                cancel_request=None,
                history=[],
                created_at=self.now().isoformat(),
                created_by=getattr(self.session, "username", None),
                total=quote["total"],
            )
            for person in priced:
                person["passenger_id"] = uuid4().hex
            apply_profile(state, record, customer_id, save_profile)
            state["bookings"][code] = record
            dep["snapshot"] = snapshot
            dep["locked"] = True
            return deepcopy(record)

        return self._change(operation)

    def request_cancel(self, booking_code, reason, expected_version=None):
        text(reason, "Lý do")

        def operation(state):
            booking = state["bookings"][booking_code]
            advance_version(booking, expected_version)
            self._future(state["departures"][booking["departure_code"]])
            if booking["status"] != "confirmed" or booking.get("cancel_request") or booking.get("reduction_request"):
                raise ValueError("Đơn sai trạng thái hoặc đã có yêu cầu hủy.")
            request = YeuCauHuy(booking_code + "-YC", booking_code, reason, self.now())
            booking["cancel_request"] = request.ly_do
            booking["cancel_requested_at"] = request.thoi_diem_yeu_cau.isoformat()
            booking["cancel_requested_by"] = getattr(self.session, "username", None)
            policy = cancel_policy(state)
            start = datetime.fromisoformat(state["departures"][booking["departure_code"]]["starts_at"])
            if policy["enabled"] and (start - request.thoi_diem_yeu_cau).total_seconds() >= policy["hours"] * 3600:
                self._decision(booking, "cancel_approved", reason, mode="auto", actor="SYSTEM")
                return "approved"
            return "pending"

        return self._change(operation)

    def resolve_cancel(self, booking_code, approve, reason, expected_version=None):
        text(reason, "Lý do xử lý")
        if type(approve) is not bool:
            raise ValueError("Quyết định hủy không hợp lệ.")

        def operation(state):
            booking = state["bookings"][booking_code]
            advance_version(booking, expected_version)
            self._future(state["departures"][booking["departure_code"]])
            if booking["status"] != "confirmed" or not booking.get("cancel_request"):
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
            self._decision(booking, "cancel_approved" if approve else "cancel_rejected", reason)

        return self._change(operation, True)

    def cancel_departure(self, code, reason):
        text(reason, "Lý do")

        def operation(state):
            dep = state["departures"][code]
            self._future(dep)
            self._log_departure(dep, "cancelled", {"status": dep["status"]}, {"status": "cancelled"}, reason)
            dep["status"] = "cancelled"
            for booking in state["bookings"].values():
                if booking["departure_code"] == code and booking["status"] == "confirmed":
                    advance_version(booking, booking.get("version", 0))
                    self._decision(booking, "departure_cancelled", reason)

        return self._change(operation, True)

    def list_bookings(self):
        self.session.require("Admin", "User")
        state = self.store.read()
        if self._expired(state):
            self._change(self._expire_requests)
            state = self.store.read()
        rows = list(state["bookings"].values())
        for row in rows:
            row.setdefault("version", 0)
            row.setdefault("cancel_request", None)
        return rows

    def amend_booking(
        self,
        code,
        add_passengers=None,
        add_service_codes=None,
        remove_passenger_indices=None,
        remove_service_codes=None,
        reason="",
        expected_version=None,
    ):
        """Supplement before departure. Reductions require Admin and an audit reason.

        Passenger indices refer to the version the caller viewed. Adding and
        removing passengers are separate actions. A full reduction uses cancellation.
        """
        additions = add_passengers or []
        new_services = add_service_codes or []
        removals = remove_passenger_indices or []
        removed_services = remove_service_codes or []
        if additions and removals:
            raise ValueError("Bổ sung và giảm hành khách phải thực hiện riêng. Không hỗ trợ thay người đã xác nhận.")
        reducing = bool(removals or removed_services)
        if reducing:
            text(reason, "Lý do giảm khách/dịch vụ")
        if len(set(removals)) != len(removals) or len(set(new_services)) != len(new_services):
            raise ValueError("Danh sách thay đổi có giá trị trùng.")
        if not (additions or new_services or reducing):
            raise ValueError("Chưa có thay đổi.")

        def operation(state):
            booking = state["bookings"][code]
            advance_version(booking, expected_version)
            dep = state["departures"][booking["departure_code"]]
            self._future(dep)
            if booking["status"] != "confirmed" or booking.get("cancel_request") or booking.get("reduction_request"):
                raise ValueError("Đơn đã hủy hoặc đang chờ duyệt hủy.")
            if additions or new_services:
                if dep["status"] != "open" or not state["tours"][dep["tour_code"]]["active"]:
                    raise ValueError("Tour hoặc đợt chưa mở bán để bổ sung.")
            if any(type(i) is not int or i < 0 or i >= len(booking["passengers"]) for i in removals):
                raise ValueError("Vị trí hành khách cần giảm không hợp lệ.")
            if len(removals) >= len(booking["passengers"]):
                raise ValueError("Muốn giảm toàn bộ hành khách, hãy dùng chức năng hủy đơn.")
            people = [deepcopy(p) for i, p in enumerate(booking["passengers"]) if i not in removals]
            selected = [item["code"] for item in booking["services"]]
            if any(c not in selected for c in removed_services):
                raise ValueError("Dịch vụ cần giảm chưa có trong đơn.")
            if any(c in selected or c in removed_services for c in new_services):
                raise ValueError("Dịch vụ bổ sung trùng hoặc mâu thuẫn.")
            selected = [c for c in selected if c not in removed_services] + new_services
            quote = self._quote(dep, dep["snapshot"], additions, selected, code, retained=people)
            people = quote["passengers"]
            for person in people:
                if "passenger_id" not in person:
                    person["passenger_id"] = uuid4().hex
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
                    action="amended", code=code,
                    before=dict(count=len(previous_passengers), total=previous_total),
                    after=dict(count=len(people), total=booking["total"]),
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

    def _quote(self, dep, snapshot, passengers, selected, booking_code="PREVIEW", *, retained=()):
        if not isinstance(passengers, list) or not (passengers or retained):
            raise ValueError("Cần ít nhất một hành khách để tính giá.")
        if len(selected) != len(set(selected)):
            raise ValueError("Dịch vụ bị chọn trùng.")
        on = datetime.fromisoformat(dep["starts_at"]).date()
        new_people = []
        try:
            for index, person in enumerate(passengers):
                domain = DomainMapper.passenger(person, booking_code, index)
                birth = date.fromisoformat(person["birth_date"])
                clean = dict(name=domain.ho_ten, birth_date=birth.isoformat())
                if "profile_id" in person:
                    clean["profile_id"] = text(person["profile_id"], "Mã hành khách đã lưu")
                if "representative" in person:
                    if type(person["representative"]) is not bool:
                        raise ValueError("Lựa chọn người đại diện không hợp lệ.")
                    clean["representative"] = person["representative"]
                new_people.append(clean)
            priced = priced_tickets(retained, ConfirmedFarePolicy())
            tickets = priced_tickets(new_people, AgeBandFarePolicy(snapshot["price_bands"], on, self.now().date()))
            if any(p.get("representative") and p["age"] < MIN_REPRESENTATIVE_AGE for p in tickets):
                raise ValueError(f"Đại diện đoàn phải đủ {MIN_REPRESENTATIVE_AGE} tuổi vào ngày khởi hành. "
                                 "Vui lòng bỏ chọn hoặc chọn người khác.")
            priced.extend(tickets)
            names = {(p["name"].casefold(), p["birth_date"]) for p in priced}
            ids = [p["profile_id"] for p in priced if "profile_id" in p]
            if len(names) != len(priced) or len(ids) != len(set(ids)):
                raise ValueError("Hành khách đã có trong đơn. Vui lòng kiểm tra danh sách.")
            if sum(p.get("representative", False) for p in priced) > 1:
                raise ValueError("Chỉ chọn một hành khách đại diện.")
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
            starts_at=dep["starts_at"],
            trip=dict(departure_code=dep["code"], tour_code=dep["tour_code"],
                      name=snapshot["name"], destination=snapshot["destination"], days=snapshot["days"],
                      itinerary=[
                          dict(day=day["day"], activities=[
                              {key: item[key] for key in ("start", "end", "place", "description")}
                              for item in day["activities"]
                          ]) for day in snapshot["itinerary"]
                      ]),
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
