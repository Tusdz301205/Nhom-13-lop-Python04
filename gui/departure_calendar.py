"""Lịch tháng đọc trực tiếp dữ liệu điều hành, danh sách ngày có vùng cuộn."""
from datetime import date
from tkinter import ttk

from gui.widgets import Dialog, DataTable, button, wrapped_label


class DepartureCalendar(Dialog):
    def __init__(self, view):
        self.view = view
        self.selected_day = None
        today = view.app.service.now().date()
        self.year, self.month = today.year, today.month
        super().__init__(view.app, "Lịch khởi hành", 820)
        self.geometry(f"820x{max(430, min(650, view.app.root.winfo_height() - 30))}")
        toolbar = ttk.Frame(self.body)
        toolbar.pack(fill="x")
        ttk.Button(toolbar, text="« Năm", command=lambda: self.change_month(-12)).pack(side="left")
        ttk.Button(toolbar, text="‹ Tháng", command=lambda: self.change_month(-1)).pack(side="left", padx=2)
        self.heading = ttk.Label(toolbar, anchor="center", font=("Segoe UI", 13, "bold"))
        self.heading.pack(side="left", fill="x", expand=True)
        ttk.Button(toolbar, text="Tháng ›", command=lambda: self.change_month(1)).pack(side="left", padx=2)
        ttk.Button(toolbar, text="Năm »", command=lambda: self.change_month(12)).pack(side="left")
        ttk.Button(toolbar, text="Tháng này", command=self.current_month).pack(side="right", padx=6)
        self.month_grid = ttk.Frame(self.body)
        self.month_grid.pack(fill="x", pady=10)
        wrapped_label(self.body, "! Có chuyến sắp đầy, gần hết chỗ hoặc hết chỗ. Chọn ngày để xem chi tiết.")
        self.day_heading = wrapped_label(self.body, "", font=("Segoe UI", 11, "bold"))
        self.table = DataTable(self.body, [("code", "Mã đợt"), ("time", "Giờ đi"), ("tour", "Tour"),
            ("status", "Trạng thái"), ("remaining", "Còn chỗ")], height=5)
        self.table.pack(fill="both", expand=True)
        self.table.tree.bind("<<TreeviewSelect>>", lambda event: self.update_actions())
        self.table.tree.bind("<Double-1>", lambda event: self.app.guard(self.open_detail))
        self.save_button.configure(text="Xem chi tiết đợt", command=lambda: self.app.guard(self.open_detail))
        self.book_button = button(self.actions, "Đăng ký khách", lambda: self.app.guard(self.book))
        button(self.actions, "Làm mới lịch", lambda: self.app.guard(self.refresh))
        self.refresh()

    def change_month(self, offset):
        value = self.year * 12 + self.month - 1 + offset
        year, month = divmod(value, 12)
        if not 1 <= year <= 9999:
            return
        self.year, self.month = year, month + 1
        self.selected_day = None
        self.app.guard(self.refresh)

    def current_month(self):
        now = self.app.service.now()
        self.year, self.month = now.year, now.month
        self.selected_day = now.date().isoformat()
        self.app.guard(self.refresh)

    def refresh(self):
        self.data = self.app.service.departure_month(self.year, self.month)
        self.heading.configure(text=f"Tháng {self.month:02}/{self.year}")
        for child in self.month_grid.winfo_children():
            child.destroy()
        for column, label in enumerate(("T2", "T3", "T4", "T5", "T6", "T7", "CN")):
            self.month_grid.columnconfigure(column, weight=1, uniform="month")
            ttk.Label(self.month_grid, text=label, anchor="center").grid(row=0, column=column, sticky="ew")
        self.day_buttons = {}
        for row_index, week in enumerate(self.data["weeks"], 1):
            for column, day in enumerate(week):
                if not day:
                    continue
                key = date(self.year, self.month, day).isoformat()
                departures = self.data["days"].get(key, [])
                count = len(departures)
                warning = " !" if any(row["capacity_warning"] for row in departures) else ""
                label = f"{day}\n{count} chuyến{warning}" if count else f"{day}\n"
                control = ttk.Button(self.month_grid, text=label, width=8,
                    command=lambda value=key: self.select_day(value))
                control.grid(row=row_index, column=column, sticky="nsew", padx=1, pady=1)
                self.day_buttons[key] = control
        prefix = f"{self.year:04}-{self.month:02}-"
        if not self.selected_day or not self.selected_day.startswith(prefix):
            self.selected_day = next(iter(self.data["days"]), prefix + "01")
        self.select_day(self.selected_day)

    def select_day(self, key):
        self.selected_day = key
        self.records = {row["code"]: row for row in self.data["days"].get(key, [])}
        self.day_heading.configure(text=f"Ngày {date.fromisoformat(key):%d/%m/%Y} · {len(self.records)} đợt")
        for day, control in self.day_buttons.items():
            control.configure(style="Primary.TButton" if day == key else "TButton")
        self.table.fill((code, (code, row["starts_at"][11:16], row["tour_name"],
            row["calendar_status"], row["remaining"] if row["bookable"] else "—")) for code, row in self.records.items())
        self.update_actions()

    def update_actions(self):
        selected = self.table.tree.selection()
        code = selected[0] if selected else None
        self.save_button.configure(state="normal" if code in self.records else "disabled")
        record = self.records.get(code)
        self.book_button.configure(state="normal" if record and record["bookable"] else "disabled")

    def open_detail(self):
        code = self.table.selected()
        if not self.view.can_leave():
            return
        self.view.draft = None
        self.view.clear_filters()
        if code not in self.view.records:
            raise ValueError("Đợt đã thay đổi. Hãy làm mới lịch.")
        self.destroy()
        self.view.open_departure(code)

    def book(self):
        code = self.table.selected()
        if code not in {row["code"] for row in self.app.service.available_departures()}:
            self.refresh()
            raise ValueError("Đợt vừa thay đổi hoặc đã hết chỗ. Hãy chọn lại.")
        if self.app.show_booking(code) is not None:
            self.destroy()
