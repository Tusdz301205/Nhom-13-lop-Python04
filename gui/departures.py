"""Tìm kiếm và quản lý đợt khởi hành."""

import webbrowser
import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
from tkcalendar import DateEntry
from published_catalog import load_published_references
from gui.widgets import DataTable, Dialog, STATUS, button, field, header, money
from gui.bookings import booking_dialog, reason_dialog


class DepartureView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        bar = header(
            self,
            "Đợt khởi hành",
            "Tìm theo ngày, điểm đến và giá vé người lớn. Mỗi hành khách chiếm một chỗ.",
        )
        button(bar, "Đăng ký khách", lambda: app.guard(self.book), True)
        button(bar, "Làm mới", lambda: app.guard(self.refresh))
        button(bar, "Lịch công bố", lambda: app.guard(self.published_schedule))
        if app.session.role == "Admin":
            button(bar, "Tạo đợt", lambda: app.guard(self.create))
            button(bar, "Mở / đóng", lambda: app.guard(self.toggle))
            button(bar, "Sức chứa / chi phí", lambda: app.guard(self.capacity))
            button(bar, "Hủy đợt", lambda: app.guard(self.cancel))
        filters = ttk.Frame(self)
        filters.pack(fill="x", pady=(0, 12))
        date_row = ttk.Frame(filters)
        date_row.pack(fill="x", pady=(0, 7))
        self.use_day = tk.BooleanVar()
        ttk.Checkbutton(date_row, text="Lọc ngày khởi hành", variable=self.use_day).pack(side="left")
        self.day = DateEntry(date_row, date_pattern="yyyy-mm-dd", width=12)
        self.day.pack(side="left", padx=10)
        input_row = ttk.Frame(filters)
        input_row.pack(fill="x")
        self.filters = {}
        for index, (key, label) in enumerate(
            [("destination", "Điểm đến"), ("min_price", "Giá từ (đ)"), ("max_price", "Giá đến (đ)")]
        ):
            group = ttk.Frame(input_row)
            group.grid(row=0, column=index, sticky="ew", padx=(0, 12))
            input_row.columnconfigure(index, weight=1)
            ttk.Label(group, text=label, style="Muted.TLabel").pack(anchor="w", pady=(0, 4))
            entry = ttk.Entry(group, width=12)
            entry.pack(fill="x")
            entry.bind("<Return>", lambda event: app.guard(self.refresh))
            self.filters[key] = entry
        button(filters, "Áp dụng bộ lọc", lambda: app.guard(self.refresh))
        self.table = DataTable(
            self,
            [
                ("code", "Mã đợt"),
                ("tour", "Tour"),
                ("date", "Khởi hành"),
                ("destination", "Điểm đến"),
                ("price", "Giá người lớn"),
                ("remaining", "Chỗ còn"),
                ("status", "Trạng thái"),
            ],
        )
        self.table.pack(fill="both", expand=True)
        self.refresh()

    def refresh(self):
        values = {key: widget.get().strip() for key, widget in self.filters.items()}
        values["min_price"] = int(values["min_price"] or 0)
        values["max_price"] = int(values["max_price"]) if values["max_price"] else None
        rows = self.app.service.search(day=self.day.get() if self.use_day.get() else "", **values)
        self.records = {r["code"]: r for r in rows}
        self.table.fill(
            (
                r["code"],
                (
                    r["code"],
                    r["tour_name"],
                    r["starts_at"].replace("T", " "),
                    r["destination"],
                    money(r["price"]),
                    r["remaining"],
                    STATUS[r["status"]],
                ),
            )
            for r in rows
        )


    def published_schedule(self):
        sources = load_published_references()
        choices = {
            f"{tour['code']} · {tour['name']}": sources[tour["code"]]
            for tour in self.app.service.list_tours()
            if tour["code"] in sources
        }
        if not choices:
            raise ValueError("Kho hiện tại chưa có tour kèm lịch công bố.")

        dialog = Dialog(self.app, "Lịch công bố của nhà cung cấp", 780)
        ttk.Label(
            dialog.body,
            text="Tra cứu lịch và giá trước khi xác nhận chỗ với đơn vị khai thác.",
            style="Muted.TLabel",
            wraplength=480,
        ).pack(anchor="w")
        tour_picker = field(dialog.body, "Tour", choices=list(choices))
        details = ttk.Frame(dialog.body)
        details.pack(fill="x", pady=(12, 0))
        sections = (
            ("Lịch công bố", "schedule"),
            ("Giá công bố", "price"),
            ("Dịch vụ bao gồm", "included"),
            ("Lưu ý", "conditions"),
            ("Số khách tối đa theo nguồn", "max_guests"),
            ("Nhà cung cấp hoặc nguồn công bố", "provider"),
        )
        labels = []
        for title, key in sections:
            ttk.Label(details, text=title, font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 3))
            label = ttk.Label(details, justify="left")
            label.pack(anchor="w", pady=(0, 12))
            labels.append((label, key))

        def wrap(event):
            for label, _ in labels:
                label.configure(wraplength=max(180, event.width - 8))

        def show_details(event=None):
            source = choices[tour_picker.get()]
            for label, key in labels:
                label.configure(text=source[key] or "Chưa công bố")

        def open_source():
            if not webbrowser.open_new_tab(choices[tour_picker.get()]["url"]):
                raise ValueError("Không mở được trình duyệt mặc định.")

        details.bind("<Configure>", wrap)
        tour_picker.bind("<<ComboboxSelected>>", show_details)
        dialog.save_button.configure(text="Mở trang nguồn")
        dialog.commit(open_source, close=False)
        show_details()
        return dialog

    def create(self):
        tours = {t["code"]: t for t in self.app.service.list_tours()}
        if not tours:
            raise ValueError("Hãy tạo Tour trước khi tạo đợt khởi hành.")
        dialog = Dialog(self.app, "Tạo đợt khởi hành")
        code = field(dialog.body, "Mã đợt")
        tour = field(dialog.body, "Tour", choices=[f"{t['code']} · {t['name']}" for t in tours.values()])
        day = field(dialog.body, "Ngày khởi hành", kind="date")
        time = field(dialog.body, "Giờ khởi hành HH:MM", "08:00")
        capacity = field(dialog.body, "Sức chứa", "20")
        fixed = field(dialog.body, "Chi phí cố định dự kiến VND", "0")
        variable = field(dialog.body, "Chi phí dự kiến mỗi khách VND", "0")
        panel = ttk.LabelFrame(dialog.body, text="Dịch vụ áp dụng riêng cho đợt", padding=10)
        panel.pack(fill="x", pady=12)
        selected = {}

        def services(event=None):
            for child in panel.winfo_children():
                child.destroy()
            selected.clear()
            for s in tours[tour.get().split(" · ")[0]]["services"]:
                selected[s["code"]] = field(
                    panel,
                    f"{s['name']} · {money(s['price'])}/{'người' if s['unit'] == 'person' else 'đơn'}",
                    False,
                    "check",
                )
            if not selected:
                ttk.Label(panel, text="Tour chưa có dịch vụ bổ sung.").pack(anchor="w")

        tour.bind("<<ComboboxSelected>>", services)
        services()
        dialog.commit(
            lambda: self.app.service.create_departure(
                code.get().strip(),
                tour.get().split(" · ")[0],
                day.get() + "T" + time.get().strip(),
                int(capacity.get()),
                int(fixed.get()),
                int(variable.get()),
                service_codes=[key for key, w in selected.items() if w.get()],
            )
        )
        dialog.entries = dict(
            code=code, tour=tour, day=day, time=time, capacity=capacity, fixed=fixed, variable=variable
        )
        dialog.selected_services = selected
        return dialog

    def toggle(self):
        code = self.table.selected()
        if messagebox.askyesno("Mở / đóng bán", f"Đổi trạng thái đợt {code}?", parent=self.app.root):
            self.app.service.set_departure_open(code, self.records[code]["status"] != "open")
            self.refresh()

    def capacity(self):
        code = self.table.selected()
        record = self.records[code]
        dialog = Dialog(self.app, "Sức chứa và chi phí dự kiến")
        capacity = field(dialog.body, "Sức chứa", record["capacity"])
        fixed = field(dialog.body, "Chi phí cố định dự kiến VND", record["fixed_cost"])
        variable = field(dialog.body, "Chi phí mỗi khách dự kiến VND", record["per_person_cost"])

        def save():
            self.app.service.update_departure_settings(
                code, int(capacity.get()), int(fixed.get()), int(variable.get())
            )

        dialog.commit(save)
        return dialog

    def cancel(self):
        code = self.table.selected()
        return reason_dialog(
            self.app,
            "Hủy toàn bộ đợt và các đơn liên quan",
            lambda reason: self.app.service.cancel_departure(code, reason),
        )

    def book(self):
        return booking_dialog(self.app, self.table.selected())
