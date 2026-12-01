"""Các màn hình Tkinter gọi tầng nghiệp vụ và hiển thị lỗi có hướng dẫn."""
import json
import csv
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import date

from tkcalendar import DateEntry


class DataTable(ttk.Frame):
    """Bảng dữ liệu có thanh cuộn và lựa chọn một dòng."""

    def __init__(self, parent, columns):
        super().__init__(parent)
        self.tree = ttk.Treeview(self, columns=[key for key, _ in columns], show="headings", selectmode="browse")
        for key, title in columns:
            self.tree.heading(key, text=title)
            self.tree.column(key, width=145, minwidth=80)
        scroll = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

    def fill(self, rows):
        self.tree.delete(*self.tree.get_children())
        for key, values in rows:
            self.tree.insert("", "end", iid=str(key), values=values)

    def selected(self):
        values = self.tree.selection()
        if not values:
            raise ValueError("Hãy chọn một dòng trong bảng.")
        return values[0]


class Form(tk.Toplevel):
    """Hộp nhập dữ liệu với kiểu entry, password, date và JSON."""

    def __init__(self, parent, title, fields, on_submit):
        super().__init__(parent)
        self.title(title)
        self.transient(parent)
        self.widgets = {}
        self.fields = fields
        body = ttk.Frame(self, padding=18)
        body.grid(sticky="nsew")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        body.columnconfigure(1, weight=1)
        for row, (key, label, kind, value) in enumerate(fields):
            ttk.Label(body, text=label).grid(row=row, column=0, sticky="nw", padx=(0, 16), pady=5)
            if kind == "json":
                widget = tk.Text(body, width=64, height=4, wrap="word", font=("Consolas", 10))
                widget.insert("1.0", json.dumps(value, ensure_ascii=False, indent=2))
            elif kind == "date":
                widget = DateEntry(body, date_pattern="yyyy-mm-dd", width=23)
                widget.set_date(value or date.today())
            else:
                widget = ttk.Entry(body, width=42, show="*" if kind == "password" else "")
                widget.insert(0, str(value))
            widget.grid(row=row, column=1, sticky="ew", pady=5)
            self.widgets[key] = widget

        def submit():
            try:
                values = {}
                for key, _, kind, _ in fields:
                    widget = self.widgets[key]
                    raw = widget.get("1.0", "end").strip() if kind == "json" else widget.get()
                    if kind not in ('password', 'json'):
                        raw = raw.strip()
                    values[key] = json.loads(raw) if kind == "json" else raw
                on_submit(values)
            except (ValueError, TypeError, KeyError, AttributeError, OSError) as exc:
                detail = f"Thiếu mã hoặc trường dữ liệu {exc}. Kiểm tra cấu trúc JSON và mã liên kết." if isinstance(exc, KeyError) else str(exc)
                if isinstance(exc, (AttributeError, TypeError)):
                    detail = "Kiểu dữ liệu chưa đúng. Kiểm tra danh sách và các trường trong JSON. " + detail
                messagebox.showerror("Kiểm tra dữ liệu", detail, parent=self)
                return
            self.destroy()

        ttk.Button(body, text="Lưu", command=submit).grid(row=len(fields), column=1, sticky="e", pady=(12, 0))
        self.bind("<Escape>", lambda event: self.destroy())
        self.grab_set()


class TourApp:
    def __init__(self, root, service, session):
        self.root = root
        self.service = service
        self.session = session
        root.title("Nhóm 13 · Quản lý Tour và Lịch trình Du lịch")
        root.geometry("1180x780")
        root.minsize(960, 650)
        ttk.Style(root).configure("Treeview", rowheight=28)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.login_screen()

    def clear(self):
        for child in self.root.winfo_children():
            child.destroy()

    def guard(self, action):
        try:
            return action()
        except (ValueError, TypeError, KeyError, AttributeError, OSError) as exc:
            detail = f"Không tìm thấy mã hoặc trường dữ liệu {exc}. Hãy làm mới và kiểm tra mã liên kết." if isinstance(exc, KeyError) else str(exc)
            messagebox.showerror("Không thể thực hiện", detail, parent=self.root)

    def close(self):
        if messagebox.askyesno("Thoát ứng dụng", "Bạn muốn đóng ứng dụng?", parent=self.root):
            self.root.destroy()

    def login_screen(self):
        self.clear()
        body = ttk.Frame(self.root, padding=30)
        body.place(relx=.5, rely=.5, anchor="center")
        setup = self.session.needs_setup()
        ttk.Label(body, text="QUẢN LÝ TOUR", font=("Segoe UI", 22, "bold")).grid(row=0, columnspan=2, pady=(0, 20))
        ttk.Label(body, text="Tạo tài khoản Admin đầu tiên" if setup else "Đăng nhập tài khoản nội bộ").grid(row=1, columnspan=2, pady=(0, 15))
        ttk.Label(body, text="Tên đăng nhập").grid(row=2, column=0, sticky="w", pady=8)
        username = ttk.Entry(body, width=30)
        username.grid(row=2, column=1, padx=10)
        ttk.Label(body, text="Mật khẩu").grid(row=3, column=0, sticky="w", pady=8)
        password = ttk.Entry(body, width=30, show="*")
        password.grid(row=3, column=1, padx=10)

        def login():
            if setup:
                self.session.setup_admin(username.get(), password.get())
            self.session.login(username.get(), password.get())
            self.home()

        ttk.Button(body, text="Tạo Admin" if setup else "Đăng nhập", command=lambda: self.guard(login)).grid(row=4, columnspan=2, pady=20)
        password.bind("<Return>", lambda event: self.guard(login))
        username.focus_set()

    def home(self):
        self.clear()
        bar = ttk.Frame(self.root, padding=12)
        bar.pack(fill="x")
        ttk.Label(bar, text=f"NHÓM 13 · Vai trò {self.session.role}", font=("Segoe UI", 13, "bold")).pack(side="left")
        ttk.Button(bar, text="Đăng xuất", command=self.logout).pack(side="right", padx=4)
        ttk.Button(bar, text="Đổi mật khẩu", command=self.password_form).pack(side="right", padx=4)
        if self.session.role == "Admin":
            ttk.Button(bar, text="Tạo nhân viên", command=self.user_form).pack(side="right", padx=4)
        self.tabs = ttk.Notebook(self.root)
        self.tabs.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self.build_tours()
        self.build_departures()
        self.build_bookings()
        self.build_stats()
        self.refresh()

    def tab(self, title):
        frame = ttk.Frame(self.tabs, padding=12)
        self.tabs.add(frame, text=title)
        return frame

    def buttons(self, frame, commands):
        bar = ttk.Frame(frame)
        bar.pack(fill="x", pady=(0, 10))
        for label, action in commands:
            ttk.Button(bar, text=label, command=lambda fn=action: self.guard(fn)).pack(side="left", padx=(0, 8))
        return bar

    def logout(self):
        self.session.logout()
        self.login_screen()

    def password_form(self):
        Form(self.root, "Đổi mật khẩu", [("old", "Mật khẩu hiện tại", "password", ""), ("new", "Mật khẩu mới", "password", "")], lambda v: self.session.change_password(v["old"], v["new"]))

    def user_form(self):
        Form(self.root, "Tạo nhân viên", [("user", "Tên đăng nhập", "entry", ""), ("password", "Mật khẩu", "password", "")], lambda v: self.session.create_user(v["user"], v["password"]))

    def build_tours(self):
        frame = self.tab("Tour và lịch trình")
        commands = [("Xem lịch trình", self.show_itinerary), ("Làm mới", self.refresh)]
        if self.session.role == "Admin":
            commands += [("Thêm tour", lambda: self.tour_form(False)), ("Sửa tour", lambda: self.tour_form(True)), ("Bật / ngừng kinh doanh", self.toggle_tour), ("Xóa tour", self.delete_tour)]
        self.buttons(frame, commands)
        self.tours = DataTable(frame, [("code", "Mã tour"), ("name", "Tên tour"), ("destination", "Điểm đến"), ("days", "Số ngày"), ("status", "Kinh doanh")])
        self.tours.pack(fill="both", expand=True)
        self.tours.tree.bind("<Double-1>", lambda event: self.guard(self.show_itinerary))

    def refresh(self):
        self.tours.fill((t['code'], (t['code'], t['name'], t['destination'], t['days'], "Hoạt động" if t['active'] else "Ngừng")) for t in self.service.list_tours())
        self.search_departures()
        self.bookings.fill((b['code'], (b['code'], b['departure_code'], b['contact']['name'], len(b['passengers']), f"{b['total']:,}", b['status'], "Chờ duyệt" if b['cancel_request'] else "")) for b in self.service.list_bookings())
        if self.session.role == "Admin":
            self.refresh_stats()

    def tour_form(self, edit):
        current = self.service.store.read()['tours'][self.tours.selected()] if edit else dict(code="", name="", destination="", days=1, price_bands=[{'min_age': 0, 'max_age': 120, 'price': 0}], itinerary=[{'day': 1, 'activities': [{'start': '08:00', 'end': '10:00', 'place': '', 'description': ''}]}], services=[], active=False)
        fields = [(key, label, "entry", current[key]) for key, label in [("code", "Mã tour"), ("name", "Tên tour"), ("destination", "Điểm đến"), ("days", "Số ngày")]]
        fields += [("price_bands", "Bảng giá theo tuổi (JSON)\nAdmin khai báo giá VND", "json", current['price_bands']), ("itinerary", "Lịch trình (JSON)", "json", current['itinerary']), ("services", "Dịch vụ (JSON)\ncode, name, price, unit\nunit = person hoặc order", "json", current['services'])]
        def save(values):
            if edit and values['code'] != current['code']:
                raise ValueError("Mã tour đang sửa phải giữ nguyên.")
            values['days'] = int(values['days'])
            values['active'] = current['active']
            method = self.service.save_tour if edit else self.service.create_tour
            method(**values)
            self.refresh()
        Form(self.root, "Sửa tour" if edit else "Tạo tour ngừng kinh doanh", fields, save)

    def toggle_tour(self):
        code = self.tours.selected()
        tour = self.service.store.read()['tours'][code]
        if messagebox.askyesno("Trạng thái tour", f"Đổi trạng thái kinh doanh tour {code}?", parent=self.root):
            self.service.set_tour_active(code, not tour['active'])
            self.refresh()

    def delete_tour(self):
        code = self.tours.selected()
        if messagebox.askyesno("Xóa tour", f"Xóa tour {code}?", parent=self.root):
            self.service.delete_tour(code)
            self.refresh()

    def show_itinerary(self):
        tour = self.service.store.read()['tours'][self.tours.selected()]
        window = tk.Toplevel(self.root)
        window.title("Lịch trình chuẩn · " + tour['name'])
        window.geometry("850x580")
        table = DataTable(window, [("day", "Ngày"), ("start", "Bắt đầu"), ("end", "Kết thúc"), ("place", "Địa điểm"), ("description", "Hoạt động")])
        table.pack(fill="both", expand=True, padx=12, pady=12)
        places = []
        rows = []
        for day in tour['itinerary']:
            for activity in day['activities']:
                rows.append((len(rows), (day['day'], activity['start'], activity['end'], activity['place'], activity['description'])))
                places.append(activity['place'])
        table.fill(rows)
        ttk.Label(window, text="Tuyến tham quan theo thứ tự hoạt động").pack(anchor="w", padx=12)
        canvas = tk.Canvas(window, height=130, background="#f2f6fa", highlightthickness=0)
        canvas.pack(fill="x", padx=12, pady=12)
        def draw(event):
            canvas.delete("all")
            for index, place in enumerate(places):
                x = 50 + index * max(1, (event.width - 100)) / max(1, len(places) - 1)
                if index:
                    canvas.create_line(previous, 45, x, 45, fill="#287c83", width=3, arrow="last")
                canvas.create_oval(x-6, 39, x+6, 51, fill="#287c83", outline="")
                canvas.create_text(x, 75 + (index % 2)*25, text=place, width=110)
                previous = x
        canvas.bind("<Configure>", draw)

    def build_departures(self):
        frame = self.tab("Đợt khởi hành · Tìm kiếm")
        filters = ttk.Frame(frame)
        filters.pack(fill="x", pady=(0, 12))
        self.filter_day = DateEntry(filters, date_pattern="yyyy-mm-dd", width=12)
        self.use_day = tk.BooleanVar(value=False)
        ttk.Checkbutton(filters, text="Ngày", variable=self.use_day).pack(side="left")
        self.filter_day.pack(side="left", padx=5)
        self.filters = {}
        for key, label in [("destination", "Điểm đến"), ("min_price", "Giá từ"), ("max_price", "Đến")]:
            ttk.Label(filters, text=label).pack(side="left", padx=(10, 3))
            entry = ttk.Entry(filters, width=15)
            entry.pack(side="left")
            self.filters[key] = entry
        ttk.Button(filters, text="Tìm kiếm", command=lambda: self.guard(self.search_departures)).pack(side="left", padx=8)
        commands = [("Đăng ký khách", self.booking_form)]
        if self.session.role == "Admin":
            commands += [("Tạo đợt", self.departure_form), ("Mở / đóng bán", self.toggle_departure), ("Đổi sức chứa", self.capacity_form), ("Hủy đợt", self.cancel_departure)]
        self.buttons(frame, commands)
        self.departures = DataTable(frame, [("code", "Mã đợt"), ("tour", "Tour"), ("date", "Khởi hành"), ("destination", "Điểm đến"), ("price", "Giá tham chiếu"), ("remaining", "Chỗ còn"), ("status", "Trạng thái")])
        self.departures.pack(fill="both", expand=True)

    def search_departures(self):
        values = {key: entry.get().strip() for key, entry in self.filters.items()}
        values['min_price'] = int(values['min_price'] or 0)
        values['max_price'] = int(values['max_price']) if values['max_price'] else None
        values['day'] = self.filter_day.get() if self.use_day.get() else ''
        rows = self.service.search(**values)
        self.departures.fill((d['code'], (d['code'], d['tour_name'], d['starts_at'], d['destination'], f"{d['price']:,}", d['remaining'], d['status'])) for d in rows)

    def departure_form(self):
        def save(v):
            v['starts_at'] = v.pop('day') + 'T' + v.pop('time')
            for key in ('capacity', 'fixed_cost', 'per_person_cost'):
                v[key] = int(v[key])
            self.service.create_departure(**v)
            self.refresh()
        Form(self.root, "Tạo đợt khởi hành đóng bán", [("code", "Mã đợt", "entry", ""), ("tour_code", "Mã tour", "entry", ""), ("day", "Ngày khởi hành", "date", date.today()), ("time", "Giờ khởi hành HH:MM", "entry", "08:00"), ("capacity", "Sức chứa", "entry", "20"), ("fixed_cost", "Chi phí cố định dự kiến", "entry", "0"), ("per_person_cost", "Chi phí mỗi khách dự kiến", "entry", "0")], save)

    def toggle_departure(self):
        code = self.departures.selected()
        current = self.service.store.read()['departures'][code]
        if messagebox.askyesno("Mở / đóng bán", f"Đổi trạng thái bán của đợt {code}?", parent=self.root):
            self.service.set_departure_open(code, current['status'] != 'open')
            self.refresh()

    def capacity_form(self):
        code = self.departures.selected()
        def save(v):
            self.service.update_capacity(code, int(v['capacity']))
            self.refresh()
        Form(self.root, "Đổi sức chứa · " + code, [("capacity", "Sức chứa mới", "entry", self.service.store.read()['departures'][code]['capacity'])], save)

    def cancel_departure(self):
        code = self.departures.selected()
        def save(v):
            if messagebox.askyesno("Hủy toàn bộ đợt", "Hủy đợt và tất cả đơn còn hiệu lực?", parent=self.root):
                self.service.cancel_departure(code, v['reason'])
                self.refresh()
        Form(self.root, "Hủy đợt · " + code, [("reason", "Lý do hủy", "entry", "")], save)

    def booking_form(self):
        code = self.departures.selected()
        state = self.service.store.read()
        departure = state['departures'][code]
        tour = departure['snapshot'] or state['tours'][departure['tour_code']]
        available = '\n'.join(f"{s['code']} · {s['name']} · {s['price']:,} VND/{s['unit']}" for s in tour['services']) or 'Chưa có dịch vụ bổ sung.'
        fields = [(key, label, "entry", "") for key, label in [("code", "Mã đơn"), ("name", "Người liên hệ"), ("email", "Email"), ("phone", "Điện thoại")]]
        fields += [("passengers", "Hành khách (JSON)", "json", [{"name": "", "birth_date": "2000-01-01"}]), ("service_codes", "Mã dịch vụ (JSON)\n" + available, "json", [])]
        def save(v):
            contact = {key: v.pop(key) for key in ('name', 'email', 'phone')}
            booking = self.service.book(departure_code=code, contact=contact, **v)
            self.refresh()
            messagebox.showinfo("Đã đăng ký", f"Mã đơn {booking['code']}\nTổng giá trị {booking['total']:,} VND", parent=self.root)
        Form(self.root, "Đăng ký khách · " + code, fields, save)

    def build_bookings(self):
        frame = self.tab("Đơn đăng ký · Yêu cầu hủy")
        commands = [("Chi tiết đơn", self.booking_detail), ("Bổ sung / điều chỉnh", self.amendment_form), ("Yêu cầu hủy", lambda: self.cancellation_form(None))]
        if self.session.role == "Admin":
            commands += [("Duyệt hủy", lambda: self.cancellation_form(True)), ("Từ chối hủy", lambda: self.cancellation_form(False))]
        self.buttons(frame, commands)
        self.bookings = DataTable(frame, [("code", "Mã đơn"), ("departure", "Mã đợt"), ("contact", "Liên hệ"), ("count", "Số khách"), ("total", "Giá trị đơn"), ("status", "Trạng thái"), ("request", "Yêu cầu hủy")])
        self.bookings.pack(fill="both", expand=True)

    def booking_detail(self):
        booking = self.service.store.read()['bookings'][self.bookings.selected()]
        window = tk.Toplevel(self.root)
        window.title("Chi tiết đơn · " + booking['code'])
        text = tk.Text(window, width=90, height=30, wrap="word")
        text.pack(fill="both", expand=True)
        text.insert("1.0", json.dumps(booking, ensure_ascii=False, indent=2))
        text.configure(state="disabled")

    def amendment_form(self):
        code = self.bookings.selected()
        fields = [("add_passengers", "Khách bổ sung (JSON)", "json", []), ("add_service_codes", "Mã dịch vụ bổ sung (JSON)", "json", [])]
        if self.session.role == "Admin":
            fields += [("remove_passenger_indices", "Vị trí khách giảm, từ 0 (JSON)", "json", []), ("remove_service_codes", "Mã dịch vụ giảm (JSON)", "json", []), ("reason", "Lý do điều chỉnh", "entry", "")]
        def save(v):
            if messagebox.askyesno("Điều chỉnh đơn", "Lưu thay đổi khách và dịch vụ của đơn?", parent=self.root):
                self.service.amend_booking(code, **v)
                self.refresh()
        Form(self.root, "Điều chỉnh đơn · " + code, fields, save)

    def cancellation_form(self, approve):
        code = self.bookings.selected()
        def save(v):
            if approve is None:
                self.service.request_cancel(code, v['reason'])
            elif messagebox.askyesno("Xử lý yêu cầu", "Xác nhận quyết định xử lý yêu cầu hủy?", parent=self.root):
                self.service.resolve_cancel(code, approve, v['reason'])
            self.refresh()
        Form(self.root, "Xử lý hủy · " + code, [("reason", "Lý do", "entry", "")], save)

    def build_stats(self):
        if self.session.role != "Admin":
            return
        frame = self.tab("Thống kê dự kiến")
        bar = self.buttons(frame, [("Thống kê", self.refresh_stats), ("Xuất JSON", self.export_stats), ("Xuất CSV", self.export_csv)])
        ttk.Label(bar, text="Tháng khởi hành YYYY-MM").pack(side="left", padx=(15, 8))
        self.stats_month = ttk.Entry(bar, width=12)
        self.stats_month.pack(side="left")
        self.stats = DataTable(frame, [("code", "Mã đợt"), ("count", "Khách"), ("capacity", "Sức chứa"), ("rate", "Lấp đầy"), ("revenue", "Doanh thu dự kiến"), ("cost", "Chi phí dự kiến")])
        self.stats.pack(fill="both", expand=True)

    def refresh_stats(self):
        rows = self.service.statistics(self.stats_month.get().strip())
        self.stats.fill((r['code'], (r['code'], r['passengers'], r['capacity'], f"{r['occupancy']:.1%}", f"{r['revenue']:,}", f"{r['cost']:,}")) for r in rows)

    def export_stats(self):
        rows = self.service.statistics(self.stats_month.get().strip())
        path = filedialog.asksaveasfilename(parent=self.root, defaultextension=".json", filetypes=[("JSON", "*.json")])
        if path:
            with open(path, 'w', encoding='utf-8') as stream:
                json.dump(rows, stream, ensure_ascii=False, indent=2)
            messagebox.showinfo("Xuất báo cáo", "Đã lưu thống kê dự kiến.", parent=self.root)

    def export_csv(self):
        rows = self.service.statistics(self.stats_month.get().strip())
        path = filedialog.asksaveasfilename(parent=self.root, defaultextension=".csv", filetypes=[("CSV", "*.csv")])
        if path:
            with open(path, 'w', encoding='utf-8-sig', newline='') as stream:
                writer = csv.DictWriter(stream, fieldnames=['code', 'passengers', 'capacity', 'occupancy', 'revenue', 'cost'])
                writer.writeheader()
                writer.writerows(rows)
            messagebox.showinfo("Xuất báo cáo", "Đã lưu thống kê dự kiến CSV.", parent=self.root)
