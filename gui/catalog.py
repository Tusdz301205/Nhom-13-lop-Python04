"""Quản lý tour và lịch trình chuẩn."""

from copy import deepcopy
import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
from gui.widgets import BLUE, DataTable, Dialog, INK, MUTED, button, field, header, list_editor


class TourView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        bar = header(self, "Quản lý Tour", "Thông tin Tour, chính sách giá và danh mục dịch vụ chuẩn.")
        self.query = ttk.Entry(bar, width=20)
        self.query.pack(side="left", padx=(0, 8))
        self.query.bind("<KeyRelease>", lambda event: self.refresh())
        button(bar, "Tìm tên / điểm đến", self.refresh)
        if app.session.role == "Admin":
            button(bar, "Thêm Tour", lambda: self.edit(False), True)
            button(bar, "Chỉnh sửa", lambda: app.guard(lambda: self.edit(True)))
            button(bar, "Bật / ngừng", lambda: app.guard(self.toggle))
            button(bar, "Xóa", lambda: app.guard(self.delete))
        self.table = DataTable(
            self,
            [
                ("code", "Mã Tour"),
                ("name", "Tên Tour"),
                ("destination", "Điểm đến"),
                ("days", "Số ngày"),
                ("status", "Kinh doanh"),
            ],
        )
        self.table.pack(fill="both", expand=True)
        self.refresh()

    def refresh(self):
        query = self.query.get().casefold()
        self.records = {r["code"]: r for r in self.app.service.list_tours()}
        self.table.fill(
            (
                r["code"],
                (
                    r["code"],
                    r["name"],
                    r["destination"],
                    r["days"],
                    "Hoạt động" if r["active"] else "Ngừng",
                ),
            )
            for r in self.records.values()
            if query in (r["name"] + r["destination"] + r["code"]).casefold()
        )

    def edit(self, existing):
        record = (
            deepcopy(self.records[self.table.selected()])
            if existing
            else dict(
                code="",
                name="",
                destination="",
                days=1,
                price_bands=[],
                services=[],
                itinerary=[],
                active=False,
            )
        )
        dialog = Dialog(self.app, "Chỉnh sửa Tour" if existing else "Thêm Tour", 780)
        destinations = sorted({r["destination"] for r in self.records.values()})
        entries = {
            "code": field(dialog.body, "Mã Tour", record["code"]),
            "name": field(dialog.body, "Tên Tour", record["name"]),
            "destination": field(
                dialog.body, "Chọn hoặc nhập điểm đến", record["destination"], "editable", destinations
            ),
            "days": field(dialog.body, "Thời lượng (ngày)", record["days"]),
        }
        if existing:
            entries["code"].configure(state="disabled")
        active = field(dialog.body, "Đang kinh doanh", record["active"], "check")
        ttk.Label(
            dialog.body,
            text="Tour mới có thể lưu ở trạng thái ngừng. Hoàn thiện trang Lịch trình trước khi kích hoạt.",
            style="Muted.TLabel",
            wraplength=650,
        ).pack(anchor="w", pady=8)
        bands = record["price_bands"]
        for band in bands:
            band.setdefault("is_adult", band["min_age"] <= 18 <= band["max_age"])
        band_table = list_editor(
            dialog.body,
            self.app,
            "Chính sách giá · chọn đúng một nhóm người lớn",
            bands,
            [
                ("min_age", "Tuổi từ"),
                ("max_age", "Tuổi đến"),
                ("price", "Giá VND"),
                ("is_adult", "Người lớn"),
            ],
            [
                ("min_age", "Tuổi nhỏ nhất", "int", 0, None),
                ("max_age", "Tuổi lớn nhất", "int", 120, None),
                ("price", "Giá vé VND do Admin khai báo", "int", "", None),
                ("is_adult", "Nhóm người lớn dùng cho tìm kiếm", "check", False, None),
            ],
        )
        service_table = list_editor(
            dialog.body,
            self.app,
            "Dịch vụ chuẩn",
            record["services"],
            [("code", "Mã"), ("name", "Dịch vụ"), ("price", "Giá VND"), ("unit", "Đơn vị")],
            [
                ("code", "Mã dịch vụ", "text", "", None),
                ("name", "Tên dịch vụ", "text", "", None),
                ("price", "Giá VND", "int", "", None),
                (
                    "unit",
                    "Cách tính phí",
                    "text",
                    "person",
                    ["person", "order"],
                ),
            ],
        )

        def save():
            values = {key: widget.get().strip() for key, widget in entries.items()}
            values["days"] = int(values["days"])
            if bands and sum(bool(b.get("is_adult")) for b in bands) != 1:
                raise ValueError("Chọn đúng một nhóm người lớn trong chính sách giá.")
            method = self.app.service.save_tour if existing else self.app.service.create_tour
            method(
                **values,
                price_bands=bands,
                services=record["services"],
                itinerary=record["itinerary"],
                active=active.get(),
            )

        dialog.commit(save)
        dialog.entries, dialog.bands, dialog.services = entries, band_table, service_table
        return dialog

    def toggle(self):
        code = self.table.selected()
        if messagebox.askyesno(
            "Trạng thái Tour", f"Đổi trạng thái kinh doanh Tour {code}?", parent=self.app.root
        ):
            self.app.service.set_tour_active(code, not self.records[code]["active"])
            self.refresh()

    def delete(self):
        code = self.table.selected()
        if messagebox.askyesno("Xóa Tour", f"Xóa Tour {code}?", parent=self.app.root):
            self.app.service.delete_tour(code)
            self.refresh()


class ItineraryView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        bar = header(
            self,
            "Lịch trình",
            "Biên tập lịch trình chuẩn nhiều ngày. Các đợt đã khóa giữ lịch trình đã chốt.",
        )
        self.tour = ttk.Combobox(bar, state="readonly", width=35)
        self.tour.pack(side="left", padx=(0, 8))
        self.tour.bind("<<ComboboxSelected>>", lambda event: self.load())
        button(bar, "Làm mới", self.refresh)
        actions = ttk.Frame(self)
        actions.pack(fill="x", pady=(0, 12))
        if app.session.role == "Admin":
            for title, fn in [
                ("Thêm ngày", self.add_day),
                ("Xóa ngày cuối", self.remove_day),
                ("Thêm hoạt động", lambda: self.activity(False)),
                ("Sửa hoạt động", lambda: self.activity(True)),
                ("Xóa hoạt động", self.remove_activity),
            ]:
                button(actions, title, lambda f=fn: app.guard(f))
        self.days = ttk.Combobox(actions, state="readonly", width=8)
        self.days.pack(side="left", padx=8)
        self.table = DataTable(
            self,
            [
                ("day", "Ngày"),
                ("start", "Bắt đầu"),
                ("end", "Kết thúc"),
                ("place", "Điểm tham quan"),
                ("description", "Nội dung"),
            ],
            8,
        )
        footer = ttk.LabelFrame(self, text="Tuyến tham quan theo thứ tự hoạt động", padding=5)
        footer.pack(side="bottom", fill="x", pady=(10, 0))
        self.canvas = tk.Canvas(footer, autostyle=False, height=110, bg="white", highlightthickness=0)
        self.canvas.pack(fill="x")
        route_scroll = ttk.Scrollbar(footer, orient="horizontal", command=self.canvas.xview)
        route_scroll.pack(fill="x")
        self.canvas.configure(xscrollcommand=route_scroll.set)
        self.table.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda event: self.draw())
        self.record = None
        self.refresh()

    def refresh(self):
        records = self.app.service.list_tours()
        self.records = {r["code"]: r for r in records}
        self.tour.configure(values=[f"{r['code']} · {r['name']}" for r in records])
        if records and self.tour.get().split(" · ")[0] not in self.records:
            self.tour.current(0)
        self.load()

    def load(self):
        self.record = deepcopy(self.records.get(self.tour.get().split(" · ")[0]))
        self.table.fill([])
        if self.record:
            self.days.configure(values=list(range(1, len(self.record["itinerary"]) + 1)))
            if self.record["itinerary"]:
                self.days.current(0)
            self.table.fill(
                (f"{i}-{j}", (day["day"], a["start"], a["end"], a["place"], a["description"]))
                for i, day in enumerate(self.record["itinerary"])
                for j, a in enumerate(day["activities"])
            )
        self.draw()

    def draw(self):
        self.canvas.delete("all")
        places = (
            [a["place"] for day in self.record["itinerary"] for a in day["activities"]]
            if self.record
            else []
        )
        if not places:
            self.canvas.create_text(
                25, 40, anchor="w", text="Thêm hoạt động để xây dựng tuyến tham quan.", fill=MUTED
            )
        width = max(self.canvas.winfo_width(), 140 * len(places))
        self.canvas.configure(scrollregion=(0, 0, width, 110))
        for i, place in enumerate(places):
            x = 70 + i * (width - 140) / max(1, len(places) - 1)
            if i:
                self.canvas.create_line(previous, 45, x, 45, width=3, fill=BLUE, arrow="last")
            self.canvas.create_oval(x - 13, 32, x + 13, 58, fill=BLUE, outline="")
            self.canvas.create_text(x, 45, text=str(i + 1), fill="white", font=("Segoe UI", 9, "bold"))
            self.canvas.create_text(x, 75, text=place, width=100, fill=INK)
            previous = x

    def persist(self, draft):
        self.app.service.save_tour(**draft)
        self.refresh()

    def add_day(self):
        if not self.record:
            raise ValueError("Hãy tạo và chọn một Tour.")
        draft = deepcopy(self.record)
        draft["itinerary"].append({"day": len(draft["itinerary"]) + 1, "activities": []})
        self.persist(draft)

    def remove_day(self):
        if not self.record or not self.record["itinerary"]:
            raise ValueError("Chưa có ngày để xóa.")
        if messagebox.askyesno(
            "Xóa ngày", "Xóa ngày cuối và các hoạt động của ngày đó?", parent=self.app.root
        ):
            draft = deepcopy(self.record)
            draft["itinerary"].pop()
            self.persist(draft)

    def activity(self, existing):
        if not self.record or not self.record["itinerary"]:
            raise ValueError("Thêm ngày lịch trình trước khi thêm hoạt động.")
        day_index, index = (
            map(int, self.table.selected().split("-")) if existing else (int(self.days.get()) - 1, None)
        )
        current = self.record["itinerary"][day_index]["activities"][index] if existing else {}
        dialog = Dialog(self.app, "Sửa hoạt động" if existing else "Thêm hoạt động")
        entries = {
            key: field(dialog.body, label, current.get(key, default))
            for key, label, default in [
                ("start", "Giờ bắt đầu HH:MM", "08:00"),
                ("end", "Giờ kết thúc HH:MM", "10:00"),
                ("place", "Điểm tham quan", ""),
                ("description", "Nội dung hoạt động", ""),
            ]
        }

        def save():
            draft = deepcopy(self.record)
            value = {key: entry.get().strip() for key, entry in entries.items()}
            activities = draft["itinerary"][day_index]["activities"]
            if existing:
                activities[index] = value
            else:
                activities.append(value)
            activities.sort(key=lambda a: a["start"])
            self.persist(draft)

        dialog.commit(save)
        dialog.entries = entries
        return dialog

    def remove_activity(self):
        day, index = map(int, self.table.selected().split("-"))
        if messagebox.askyesno("Xóa hoạt động", "Xóa hoạt động đang chọn?", parent=self.app.root):
            draft = deepcopy(self.record)
            draft["itinerary"][day]["activities"].pop(index)
            self.persist(draft)
