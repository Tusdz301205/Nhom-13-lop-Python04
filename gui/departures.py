"""Tìm kiếm và quản lý đợt khởi hành."""

from datetime import datetime
import webbrowser
import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
from tkcalendar import DateEntry
from published_catalog import load_published_references
from gui.widgets import Dialog, STATUS, button, error_text, field, header, money, wrapped_label
from gui.record_list import RecordList
from gui.design import PRIMARY, MUTED, SURFACE, SELECTED, SUCCESS, WARNING, DANGER, status_badge
from gui.travel_images import travel_photo
from gui.bookings import booking_dialog, reason_dialog


class DepartureView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self.filter_tour_code = None
        self.draft = None
        self.selected_code = None
        self.restoring_selection = False
        self.compact = False
        self.detail_open = False

        bar = header(self, "Đợt khởi hành", "Chọn chuyến để xem số chỗ, nhận khách hoặc điều hành đợt.")
        self.filter_button = ttk.Button(bar, text="Mở bộ lọc", command=self.toggle_filters)
        self.filter_button.pack(side="left")
        ttk.Button(bar, text="Lịch công bố", command=lambda: app.guard(self.published_schedule)).pack(side="left", padx=6)
        if app.session.role == "Admin":
            ttk.Button(bar, text="Tạo đợt", style="Primary.TButton", command=lambda: app.guard(self.create)).pack(side="right")
        self.filters_area = filters = ttk.Frame(self, padding=(6, 4))
        date_row = ttk.Frame(filters)
        date_row.pack(fill="x")
        self.use_day = tk.BooleanVar()
        ttk.Checkbutton(date_row, text="Ngày đi", variable=self.use_day).pack(side="left")
        self.day = DateEntry(date_row, date_pattern="yyyy-mm-dd", width=12)
        self.day.pack(side="left", padx=6)
        self.status_filter = ttk.Combobox(date_row, values=["Tất cả", "Mở bán", "Đóng bán", "Đã hủy"], width=12, state="readonly")
        self.status_filter.current(0)
        self.status_filter.pack(side="left", padx=6)
        self.only_seats = tk.BooleanVar()
        ttk.Checkbutton(date_row, text="Còn chỗ", variable=self.only_seats).pack(side="left")
        inputs = ttk.Frame(filters)
        inputs.pack(fill="x", pady=6)
        self.filters = {}
        for j, (key, title) in enumerate((("destination", "Điểm đến"), ("min_price", "Giá từ"), ("max_price", "Giá đến"))):
            inputs.columnconfigure(j, weight=1, uniform="filter")
            col = ttk.Frame(inputs)
            col.grid(row=0, column=j, sticky="ew", padx=(0, 6))
            self.filters[key] = field(col, title)
            self.filters[key].bind("<Return>", lambda event: app.guard(self.refresh))
        row = ttk.Frame(filters)
        row.pack(fill="x")
        button(row, "Áp dụng", lambda: app.guard(self.refresh), True)
        button(row, "Xóa bộ lọc", self.clear_filters)
        self.workspace = ttk.Frame(self)
        self.workspace.pack(fill="both", expand=True)
        self.workspace.columnconfigure(0, weight=2, uniform="trip")
        self.workspace.columnconfigure(1, weight=3, uniform="trip")
        self.table = RecordList(self.workspace, self.show_detail, height=400, photo_for=lambda code: self.records[code])
        self.table.on_activate = lambda: self.change_view(True)
        self.table.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        self.detail_panel = ttk.Frame(self.workspace, padding=16, style="Card.TFrame")
        self.detail_panel.grid(row=0, column=1, sticky="new")
        self.view_switch = ttk.Frame(self)
        self.view_switch.pack(before=self.workspace, fill="x", pady=(0, 8))
        self.list_button = ttk.Button(self.view_switch, text="Danh sách chuyến",
                                      command=lambda: self.change_view(False))
        self.list_button.pack(side="left")
        self.detail_button = ttk.Button(self.view_switch, text="Chi tiết chuyến",
                                        command=lambda: self.change_view(True))
        self.detail_button.pack(side="left", padx=8)
        self.view_switch.pack_forget()
        self.bind("<Configure>", self.reflow, add="+")
        self.refresh()

    def reflow(self, event=None):
        if event is not None and event.widget is not self:
            return
        compact = self.winfo_width() < 800
        if compact == self.compact:
            return
        self.compact = compact
        self.apply_layout()

    def change_view(self, detail):
        if not detail and not self.can_leave():
            return
        self.detail_open = detail
        self.apply_layout()
        viewport = getattr(self.app, "viewport", None)
        if viewport is not None:
            viewport.yview_moveto(0)

    def apply_layout(self):
        if self.compact:
            self.view_switch.pack(before=self.workspace, fill="x", pady=(0, 8))
            self.workspace.columnconfigure(0, weight=1, uniform="")
            self.workspace.columnconfigure(1, weight=0, uniform="")
            self.table.grid_remove()
            self.detail_panel.grid_remove()
            active = self.detail_panel if self.detail_open else self.table
            active.grid(row=0, column=0, sticky="new", padx=0)
            self.list_button.configure(style="TButton" if self.detail_open else "Primary.TButton")
            self.detail_button.configure(style="Primary.TButton" if self.detail_open else "TButton")
        else:
            self.view_switch.pack_forget()
            self.workspace.columnconfigure(0, weight=2, uniform="trip")
            self.workspace.columnconfigure(1, weight=3, uniform="trip")
            self.table.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
            self.detail_panel.grid(row=0, column=1, sticky="new", padx=0)

    def toggle_filters(self):
        if self.filters_area.winfo_manager():
            self.filters_area.pack_forget()
            self.filter_button.configure(text="Mở bộ lọc")
        else:
            self.filters_area.pack(before=self.workspace, fill="x")
            self.filter_button.configure(text="Thu bộ lọc")

    def show_orders(self, code):
        page = self.app.show("Đơn đăng ký")
        if page is not None:
            page.select_departure(code)

    def clear_filters(self):
        self.filter_tour_code = None
        self.filter_button.configure(text="Thu bộ lọc" if self.filters_area.winfo_manager() else "Mở bộ lọc")
        for widget in self.filters.values():
            widget.delete(0, "end")
        self.status_filter.current(0)
        self.only_seats.set(False)
        self.use_day.set(False)
        self.refresh()

    def select_tour(self, code):
        self.filter_tour_code = code
        if not self.filters_area.winfo_manager():
            self.toggle_filters()
        self.refresh()
        return self

    def open_departure(self, code):
        self.table.select(code, focus=False)
        self.change_view(True)
        return self

    def can_leave(self):
        if self.draft is None or not self.draft.winfo_exists() or not self.draft.has_changes():
            return True
        return messagebox.askyesno("Thay đổi chưa lưu", "Bỏ thay đổi đang soạn để tiếp tục?", parent=self.app.root)

    def show_detail(self):
        if self.restoring_selection:
            return
        code = self.table.selected() if self.records else None
        if not self.can_leave():
            self.restoring_selection = True
            self.table.select(self.selected_code, focus=False)
            self.restoring_selection = False
            return
        self.draft = None
        if code is None:
            self.detail_open = False
        self.apply_layout()
        self.selected_code = code
        panel = self.detail_panel
        for child in panel.winfo_children():
            child.destroy()
        if code is None:
            wrapped_label(panel, "Chưa có chuyến phù hợp. Hãy đổi bộ lọc hoặc tra lịch công bố.", foreground=MUTED)
            return
        record = self.records[code]
        when = datetime.fromisoformat(record["starts_at"])
        photo = ttk.Label(panel, style="Surface.TLabel")
        photo.pack(fill="x", pady=(0, 12))
        photo.configure(image=travel_photo(photo, record, size=(280, 100), radius=12))
        last_photo_width = [0]
        def resize_photo(event):
            width = max(120, (event.width // 32) * 32)
            if width != last_photo_width[0]:
                last_photo_width[0] = width
                photo.configure(image=travel_photo(photo, record, size=(width, 100), radius=12))
        photo.bind("<Configure>", resize_photo)
        tone = "success" if record["status"] == "open" else "danger" if record["status"] == "cancelled" else "neutral"
        status_badge(panel, STATUS[record["status"]], tone).pack(anchor="w")
        wrapped_label(panel, record["tour_name"], font=("Segoe UI", 15, "bold"))
        wrapped_label(panel, f"{when:%d/%m/%Y  ·  %H:%M}\n{record['destination']} · {record['code']}", foreground=MUTED)
        wrapped_label(panel, money(record["price"]) + " / người lớn", font=("Segoe UI", 13, "bold"), foreground=PRIMARY)
        used = record["capacity"] - record["remaining"]
        wrapped_label(panel, f"{used}/{record['capacity']} chỗ đã đăng ký · Còn {record['remaining']} chỗ", font=("Segoe UI", 11, "bold"))
        ratio = used / max(1, record["capacity"])
        self.capacity_indicator = tk.Canvas(panel, autostyle=False, height=24, background=SURFACE, highlightthickness=0)
        self.capacity_indicator.pack(fill="x", pady=4)

        def draw_capacity(event=None):
            canvas = self.capacity_indicator
            canvas.delete("all")
            width = max(40, canvas.winfo_width()) - 16
            canvas.create_line(8, 12, width + 8, 12, fill=SELECTED, width=12, capstyle="round")
            if used:
                canvas.create_line(8, 12, 8 + width * ratio, 12, fill=SUCCESS, width=12, capstyle="round")
        self.capacity_indicator.bind("<Configure>", draw_capacity)
        wrapped_label(panel, f"{ratio:.0%} sức chứa · {used} hành khách", foreground=MUTED)
        reason = ""
        if record["status"] == "cancelled":
            reason = "Đợt đã hủy và không thể mở lại."
        elif when <= self.app.service.now():
            reason = "Đã đến giờ khởi hành."
        elif record["tour_code"] not in self.active_tours:
            reason = "Tour đang ngừng kinh doanh."
        elif record["status"] != "open":
            reason = "Đợt đang đóng bán."
        elif record["remaining"] <= 0:
            reason = "Chuyến đã hết chỗ."
        actions = ttk.Frame(panel, style="Surface.TFrame")
        actions.pack(before=photo, fill="x", pady=(0, 12))
        register = button(actions, "Đăng ký khách", lambda: self.app.guard(self.book), True)
        if reason:
            register.configure(state="disabled")
            wrapped_label(panel, reason, foreground=WARNING)
        button(actions, "Xem đơn", lambda: self.show_orders(record["code"]))
        button(actions, "Lịch sử", lambda: self.history(record))
        if self.app.session.role == "Admin" and record["status"] == "cancelled" and not record["locked"]:
            button(actions, "Xóa đợt", lambda: self.app.guard(self.delete))
        if self.app.session.role == "Admin" and record["status"] != "cancelled":
            ttk.Separator(panel).pack(fill="x", pady=8)
            controls = ttk.Frame(panel, style="Surface.TFrame")
            controls.pack(fill="x")
            sales = button(controls, "Đóng bán" if record["status"] == "open" else "Mở bán", lambda: self.app.guard(self.toggle))
            if when <= self.app.service.now() or record["tour_code"] not in self.active_tours:
                sales.configure(state="disabled")
            menu_button = ttk.Menubutton(controls.action_area, text="Quản lý đợt")
            menu = tk.Menu(menu_button, tearoff=False)
            state = "disabled" if when <= self.app.service.now() else "normal"
            menu.add_command(label="Sức chứa và chi phí", state=state, command=lambda: self.app.guard(self.capacity))
            menu.add_command(label="Đổi lịch khởi hành", state=state, command=lambda: self.app.guard(self.reschedule))
            menu.add_command(label="Xóa đợt chưa có đơn", command=lambda: self.app.guard(self.delete),
                             state="disabled" if record["locked"] or record["status"] == "open" else "normal")
            menu.add_command(label="Hủy toàn bộ đợt", state=state, command=lambda: self.app.guard(self.cancel))
            menu_button.configure(menu=menu)
            controls.action_buttons.append(menu_button)
            controls.reflow_actions()

    def refresh(self):
        if not self.can_leave():
            return
        self.draft = None
        values = {key: widget.get().strip() for key, widget in self.filters.items()}
        values["min_price"] = int(values["min_price"] or 0)
        values["max_price"] = int(values["max_price"]) if values["max_price"] else None
        rows = self.app.service.search(day=self.day.get() if self.use_day.get() else "", **values)
        status = {"Mở bán":"open", "Đóng bán":"closed", "Đã hủy":"cancelled"}.get(self.status_filter.get())
        rows = [r for r in rows if (not status or r["status"] == status) and (not self.only_seats.get() or r["remaining"] > 0)]
        if getattr(self, "filter_tour_code", None):
            rows = [r for r in rows if r["tour_code"] == self.filter_tour_code]
        self.records = {r["code"]: r for r in rows}
        self.active_tours = {t["code"] for t in self.app.service.list_tours() if t["active"]}
        self.table.fill(
            (r["code"], r["tour_name"],
             f"{datetime.fromisoformat(r['starts_at']):%d/%m/%Y · %H:%M}\n{r['destination']} · {money(r['price'])}",
             f"{STATUS[r['status']]}  ·  Còn {r['remaining']}/{r['capacity']} chỗ")
            for r in rows
        )
        if not rows:
            self.show_detail()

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

    def create(self, tour_code=None):
        tours = {t["code"]: t for t in self.app.service.list_tours()}
        if not tours:
            raise ValueError("Hãy tạo Tour trước khi tạo đợt khởi hành.")
        dialog = Dialog(self.app, "Tạo đợt khởi hành")
        code = field(dialog.body, "Mã đợt")
        tour = field(dialog.body, "Tour", choices=[f"{t['code']} · {t['name']}" for t in tours.values()])
        if tour_code in tours:
            tour.set(f"{tour_code} · {tours[tour_code]['name']}")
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
            if hasattr(self.app, "toast"):
                self.app.toast(f"Đã cập nhật trạng thái bán · {code}")

    def capacity(self):
        if not self.can_leave():
            return self.draft
        self.draft = None
        code = self.table.selected()
        record = self.records[code]
        self.show_detail()
        panel = ttk.Frame(self.detail_panel, padding=12, style="Paper.TFrame")
        panel.pack(fill="x", pady=12)
        self.draft = panel
        wrapped_label(panel, "Sức chứa và chi phí", font=("Segoe UI", 12, "bold"))
        capacity = field(panel, "Sức chứa mới", record["capacity"])
        fixed = field(panel, "Chi phí cố định dự kiến (đ)", record["fixed_cost"])
        variable = field(panel, "Chi phí mỗi khách dự kiến (đ)", record["per_person_cost"])
        error = wrapped_label(panel, "", foreground=DANGER)
        reason = field(panel, "Lý do (bắt buộc khi giảm sức chứa)")
        panel.entries = dict(capacity=capacity, fixed=fixed, variable=variable, reason=reason)
        initial = tuple(w.get() for w in panel.entries.values())
        panel.has_changes = lambda: tuple(w.get() for w in panel.entries.values()) != initial

        def save():
            try:
                self.app.service.update_departure_settings(code, int(capacity.get()), int(fixed.get()), int(variable.get()), reason.get())
                self.draft = None
                self.refresh()
                if hasattr(self.app, "toast"):
                    self.app.toast(f"Đã cập nhật đợt {code}")
            except (ValueError, KeyError, OSError) as exc:
                error.configure(text=error_text(exc))

        controls = ttk.Frame(panel, style="Paper.TFrame")
        controls.pack(fill="x")
        panel.save_button = button(controls, "Lưu thay đổi", save, True)
        button(controls, "Bỏ chỉnh sửa", self.show_detail)
        capacity.focus_set()
        return panel

    def history(self, record):
        dialog = Dialog(self.app, "Lịch sử đợt " + record["code"])
        dialog.save_button.configure(text="Đã xem", command=dialog.destroy)
        actions = dict(created="Tạo đợt", sales="Mở / đóng bán", settings="Sức chứa và chi phí",
                       rescheduled="Đổi lịch", cancelled="Hủy đợt")
        labels = dict(tour_code="Tour", status="Trạng thái", capacity="Sức chứa",
                      starts_at="Khởi hành", fixed_cost="Chi phí cố định", per_person_cost="Chi phí mỗi khách")

        def display(key, value):
            if key == "starts_at":
                return datetime.fromisoformat(value).strftime("%d/%m/%Y %H:%M")
            if key.endswith("cost"):
                return money(value)
            return STATUS.get(value, str(value))

        if not record.get("history"):
            wrapped_label(dialog.body, "Chưa có lịch sử thay đổi.")
        for event in reversed(record.get("history", [])):
            stamp = datetime.fromisoformat(event["at"]).strftime("%d/%m/%Y %H:%M")
            wrapped_label(dialog.body, f"{actions.get(event['action'], event['action'])} · {stamp} · {event['actor']}",
                          font=("Segoe UI", 11, "bold"))
            for key, value in event["after"].items():
                old = event["before"].get(key)
                if old != value:
                    prefix = display(key, old) + " → " if old is not None else ""
                    wrapped_label(dialog.body, f"{labels.get(key, key)} · {prefix}{display(key, value)}")
            if event.get("orders"):
                wrapped_label(dialog.body, "Đơn cần liên hệ · " + ", ".join(event["orders"]))
            if event.get("reason"):
                wrapped_label(dialog.body, event["reason"], foreground=MUTED)
            ttk.Separator(dialog.body).pack(fill="x", pady=10)
        return dialog

    def reschedule(self):
        record = self.records[self.table.selected()]
        code = record["code"]
        orders = sorted(b["code"] for b in self.app.service.list_bookings()
                        if b["departure_code"] == code and b["status"] == "confirmed")
        dialog = Dialog(self.app, "Đổi lịch đợt " + code)
        old = datetime.fromisoformat(record["starts_at"])
        wrapped_label(dialog.body, "Lịch hiện tại · " + old.strftime("%d/%m/%Y %H:%M"))
        affected = ", ".join(orders) or "Chưa có đơn xác nhận"
        wrapped_label(dialog.body, "Giữ giá vé đã xác nhận. Đơn cần liên hệ · " + affected)
        day = field(dialog.body, "Ngày mới", old.date(), "date")
        hour = field(dialog.body, "Giờ mới HH:MM", old.strftime("%H:%M"))
        reason = field(dialog.body, "Lý do đổi lịch *")
        dialog.entries = dict(day=day, hour=hour, reason=reason)

        def save():
            new = day.get() + "T" + hour.get().strip()
            if not messagebox.askyesno("Xác nhận đổi lịch", f"Dời {code} sang {new.replace('T', ' ')}?\n{affected}",
                                       parent=dialog):
                return
            self.app.service.reschedule_departure(code, new, reason.get(), expected_orders=orders,
                                                  expected_start=record["starts_at"])
            dialog.destroy()
            self.app.refresh()
            self.app.toast("Đã đổi lịch · " + affected)

        dialog.commit(save, False)
        return dialog

    def delete(self):
        code = self.table.selected()
        if messagebox.askyesno("Xóa đợt", f"Xóa vĩnh viễn đợt {code} chưa từng có đơn?", parent=self.app.root):
            self.app.service.delete_departure(code)
            self.refresh()

    def cancel(self):
        code = self.table.selected()
        return reason_dialog(
            self.app,
            "Hủy toàn bộ đợt và các đơn liên quan",
            lambda reason: messagebox.askyesno("Hủy cả đợt", f"Hủy đợt {code} và toàn bộ đơn còn hiệu lực?",
                                                parent=self.app.root) and self.app.service.cancel_departure(code, reason),
        )

    def book(self):
        return booking_dialog(self.app, self.table.selected())
