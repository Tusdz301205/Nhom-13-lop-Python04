"""Đăng ký khách, báo giá, điều chỉnh và hủy đơn."""

from datetime import date
from copy import deepcopy
from tkinter import ttk
from tkinter import messagebox
from gui.widgets import DataTable, Dialog, STATUS, button, field, header, list_editor, money


def passenger_editor(parent, app, passengers):
    return list_editor(
        parent,
        app,
        "Danh sách hành khách",
        passengers,
        [("name", "Họ tên"), ("birth_date", "Ngày sinh")],
        [
            ("name", "Họ tên hành khách", "text", "", None),
            ("birth_date", "Ngày sinh · YYYY-MM-DD", "date", date.today(), None),
        ],
    )


def service_choices(parent, services, title="Dịch vụ bổ sung"):
    panel = ttk.LabelFrame(parent, text=title, padding=10)
    panel.pack(fill="x", pady=10)
    selected = {}
    for s in services:
        selected[s["code"]] = field(
            panel,
            f"{s['name']} · {money(s['price'])} / {'người' if s['unit'] == 'person' else 'đơn'}",
            False,
            "check",
        )
    if not services:
        ttk.Label(panel, text="Chưa có dịch vụ bổ sung.").pack(anchor="w")
    return selected


def booking_dialog(app, departure_code):
    departure = next(r for r in app.service.search() if r["code"] == departure_code)
    dialog = Dialog(app, f"Đăng ký khách · {departure_code}", 900)
    ttk.Label(dialog.body, text=departure["tour_name"], font=("Segoe UI", 16, "bold")).pack(anchor="w")
    ttk.Label(
        dialog.body,
        text=f"{departure['starts_at'].replace('T', ' ')} · Còn {departure['remaining']} chỗ",
        style="Muted.TLabel",
    ).pack(anchor="w", pady=6)
    entries = {
        key: field(dialog.body, label)
        for key, label in [
            ("code", "Mã đơn đăng ký"),
            ("name", "Khách hàng liên hệ"),
            ("email", "Email liên hệ"),
            ("phone", "Số điện thoại liên hệ"),
        ]
    }
    passengers = []
    passenger_table = passenger_editor(dialog.body, app, passengers)
    selected = service_choices(dialog.body, departure.get("services", []))
    ttk.Label(
        dialog.body,
        text="Bảng tính giá · tuổi được tính tại ngày khởi hành",
        font=("Segoe UI", 11, "bold"),
    ).pack(anchor="w", pady=(14, 8))
    preview = DataTable(
        dialog.body,
        [
            ("name", "Hành khách / dịch vụ"),
            ("age", "Tuổi / số lượng"),
            ("price", "Đơn giá"),
            ("total", "Thành tiền"),
        ],
        4,
    )
    preview.pack(fill="x")
    total = ttk.Label(
        dialog.body,
        text="Thêm hành khách và nhấn Tính giá để xem báo giá.",
        font=("Segoe UI", 12, "bold"),
    )
    total.pack(anchor="w", pady=12)
    displayed = [None]

    def quote():
        result = app.service.quote(
            departure_code, passengers, [c for c, w in selected.items() if w.get()]
        )
        rows = [
            (f"p{i}", (p["name"], f"{p['age']} tuổi", money(p["price"]), money(p["price"])))
            for i, p in enumerate(result["passengers"])
        ]
        rows += [
            (f"s{i}", (s["name"], s["quantity"], money(s["price"]), money(s["total"])))
            for i, s in enumerate(result["services"])
        ]
        preview.fill(rows)
        total.configure(text=f"Tổng giá trị đơn  {money(result['total'])}")
        displayed[0] = deepcopy(result)
        return result

    button(dialog.actions, "Tính giá", lambda: app.guard(quote))

    def save():
        current = app.service.quote(
            departure_code, passengers, [c for c, w in selected.items() if w.get()]
        )
        if displayed[0] is None or displayed[0] != current:
            quote()
            dialog.canvas.yview_moveto(1)
            raise ValueError("Bảng tính giá đã cập nhật. Hãy xem tổng tiền và nhấn xác nhận lại.")
        if not messagebox.askyesno(
            "Xác nhận đăng ký",
            f"Xác nhận {len(passengers)} khách, tổng {money(current['total'])}?",
            parent=dialog,
        ):
            raise ValueError("Chưa xác nhận đăng ký.")
        app.service.book(
            entries["code"].get().strip(),
            departure_code,
            {key: entries[key].get().strip() for key in ("name", "email", "phone")},
            passengers,
            [c for c, w in selected.items() if w.get()],
            expected_quote=displayed[0],
        )

    dialog.commit(save)
    dialog.save_button.configure(text="Xác nhận đăng ký")
    dialog.passengers, dialog.entries, dialog.preview, dialog.quote = passengers, entries, preview, quote
    dialog.passenger_table, dialog.selected_services = passenger_table, selected
    return dialog


class BookingView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        bar = header(self, "Đơn đăng ký", "Quản lý khách, dịch vụ và lịch sử điều chỉnh của từng đơn.")
        button(bar, "Đăng ký khách", lambda: app.show("Đợt khởi hành"), True)
        button(bar, "Chi tiết", lambda: app.guard(self.details))
        button(bar, "Điều chỉnh", lambda: app.guard(self.amend))
        button(bar, "Yêu cầu hủy", lambda: app.guard(self.request))
        button(bar, "Làm mới", self.refresh)
        self.table = DataTable(
            self,
            [
                ("code", "Mã đơn"),
                ("departure", "Mã đợt"),
                ("contact", "Khách liên hệ"),
                ("count", "Số khách"),
                ("total", "Giá trị đơn"),
                ("status", "Trạng thái"),
            ],
        )
        self.table.pack(fill="both", expand=True)
        self.refresh()

    def refresh(self):
        self.records = {r["code"]: r for r in self.app.service.list_bookings()}
        self.table.fill(
            (
                r["code"],
                (
                    r["code"],
                    r["departure_code"],
                    r["contact"]["name"],
                    len(r["passengers"]),
                    money(r["total"]),
                    STATUS[r["status"]],
                ),
            )
            for r in self.records.values()
        )

    def details(self):
        r = self.records[self.table.selected()]
        dialog = Dialog(self.app, f"Chi tiết đơn {r['code']}", 850)
        ttk.Label(
            dialog.body,
            text=f"{r['contact']['name']} · {r['contact']['email']} · {r['contact']['phone']}",
            wraplength=730,
        ).pack(anchor="w", pady=8)
        ttk.Label(
            dialog.body,
            text=f"{STATUS[r['status']]} · Giá trị {money(r['total'])}",
            font=("Segoe UI", 14, "bold"),
        ).pack(anchor="w", pady=8)
        table = DataTable(
            dialog.body,
            [("name", "Họ tên"), ("birth", "Ngày sinh"), ("age", "Tuổi khởi hành"), ("price", "Giá vé")],
            4,
        )
        table.pack(fill="x")
        table.fill(
            (i, (p["name"], p["birth_date"], p["age"], money(p["price"])))
            for i, p in enumerate(r["passengers"])
        )
        table = DataTable(
            dialog.body,
            [("name", "Dịch vụ"), ("unit", "Đơn vị"), ("quantity", "Số lượng"), ("total", "Thành tiền")],
            3,
        )
        table.pack(fill="x", pady=12)
        table.fill(
            (
                i,
                (
                    s["name"],
                    "Người" if s["unit"] == "person" else "Đơn",
                    s["quantity"],
                    money(s["total"]),
                ),
            )
            for i, s in enumerate(r["services"])
        )
        ttk.Label(dialog.body, text="Lịch sử xử lý", font=("Segoe UI", 12, "bold")).pack(
            anchor="w", pady=8
        )
        actions = {
            "cancel_approved": "Chấp thuận hủy",
            "cancel_rejected": "Từ chối hủy",
            "departure_cancelled": "Hủy cả đợt",
            "amended": "Điều chỉnh đơn",
        }
        for history in r["history"]:
            ttk.Label(
                dialog.body,
                text=f"{history.get('at', '')} · {actions.get(history.get('action'), 'Điều chỉnh')} · {history.get('reason', '')}",
                wraplength=730,
            ).pack(anchor="w", pady=4)
        if not r["history"]:
            ttk.Label(dialog.body, text="Chưa có thay đổi được ghi nhận.", style="Muted.TLabel").pack(
                anchor="w"
            )
        dialog.save_button.pack_forget()
        return dialog

    def amend(self):
        r = self.records[self.table.selected()]
        dep = next(d for d in self.app.service.search() if d["code"] == r["departure_code"])
        dialog = Dialog(self.app, f"Điều chỉnh đơn {r['code']}", 850)
        passengers = []
        passenger_editor(dialog.body, self.app, passengers)
        choices = service_choices(
            dialog.body,
            [
                s
                for s in dep.get("services", [])
                if s["code"] not in [old["code"] for old in r["services"]]
            ],
            "Dịch vụ muốn bổ sung",
        )
        remove_people, remove_services = {}, {}
        reason = None
        if self.app.session.role == "Admin":
            panel = ttk.LabelFrame(dialog.body, text="Giảm khách / dịch vụ · Admin", padding=10)
            panel.pack(fill="x", pady=10)
            for i, p in enumerate(r["passengers"]):
                remove_people[i] = field(
                    panel, f"Giảm khách {p['name']} · {p['birth_date']}", False, "check"
                )
            for s in r["services"]:
                remove_services[s["code"]] = field(panel, f"Giảm dịch vụ {s['name']}", False, "check")
            reason = field(dialog.body, "Lý do điều chỉnh / giảm")

        def save():
            if not messagebox.askyesno(
                "Điều chỉnh đơn", "Xác nhận thay đổi khách và dịch vụ?", parent=dialog
            ):
                raise ValueError("Chưa xác nhận điều chỉnh.")
            self.app.service.amend_booking(
                r["code"],
                add_passengers=passengers,
                add_service_codes=[key for key, w in choices.items() if w.get()],
                remove_passenger_indices=[key for key, w in remove_people.items() if w.get()],
                remove_service_codes=[key for key, w in remove_services.items() if w.get()],
                reason=reason.get() if reason else "",
            )

        dialog.commit(save)
        return dialog

    def request(self):
        code = self.table.selected()
        return reason_dialog(
            self.app, "Tạo yêu cầu hủy", lambda reason: self.app.service.request_cancel(code, reason)
        )


def reason_dialog(app, title, callback):
    dialog = Dialog(app, title)
    reason = field(dialog.body, "Lý do xử lý")

    def save():
        if not messagebox.askyesno(title, "Xác nhận gửi quyết định xử lý?", parent=dialog):
            raise ValueError("Chưa xác nhận thao tác.")
        callback(reason.get())

    dialog.commit(save)
    dialog.reason = reason
    return dialog


class CancellationView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        bar = header(
            self, "Yêu cầu hủy", "Yêu cầu chờ duyệt vẫn chiếm chỗ và được tính doanh thu dự kiến."
        )
        if app.session.role == "Admin":
            button(bar, "Chấp thuận hủy", lambda: app.guard(lambda: self.resolve(True)), True)
            button(bar, "Từ chối", lambda: app.guard(lambda: self.resolve(False)))
        button(bar, "Làm mới", self.refresh)
        self.table = DataTable(
            self,
            [
                ("code", "Mã đơn"),
                ("departure", "Đợt"),
                ("contact", "Liên hệ"),
                ("reason", "Lý do yêu cầu"),
                ("total", "Giá trị đơn"),
            ],
        )
        self.table.pack(fill="both", expand=True)
        self.refresh()

    def refresh(self):
        rows = [r for r in self.app.service.list_bookings() if r["cancel_request"]]
        self.table.fill(
            (
                r["code"],
                (
                    r["code"],
                    r["departure_code"],
                    r["contact"]["name"],
                    r["cancel_request"],
                    money(r["total"]),
                ),
            )
            for r in rows
        )

    def resolve(self, approve):
        code = self.table.selected()
        return reason_dialog(
            self.app,
            "Chấp thuận hủy" if approve else "Từ chối hủy",
            lambda reason: self.app.service.resolve_cancel(code, approve, reason),
        )
