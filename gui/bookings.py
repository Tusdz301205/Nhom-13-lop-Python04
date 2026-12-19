"""Đăng ký khách, báo giá, điều chỉnh và hủy đơn."""
from datetime import date, datetime
from tkinter import ttk, messagebox

from gui.record_list import RecordList
from models.pricing import passenger_age_label
from gui.design import PRIMARY, MUTED, WARNING, DANGER, status_badge
from gui.widgets import STATUS, button, field, header, list_editor, money, wrapped_label, error_text, DataTable
from services.base import BookingConflict
from services.cancellations import reduction_amount


def passenger_editor(parent, app, passengers):
    return list_editor(
        parent, app, "Danh sách hành khách", passengers,
        [("name", "Họ tên"), ("birth_date", "Ngày sinh")],
        [("name", "Họ tên hành khách", "text", "", None),
         ("birth_date", "Ngày sinh · YYYY-MM-DD", "date", date.today(), None)],
    )


def service_choices(parent, services, title="Dịch vụ bổ sung"):
    panel = ttk.LabelFrame(parent, text=title, padding=10)
    panel.pack(fill="x", pady=10)
    selected = {}
    for item in services:
        selected[item["code"]] = field(
            panel, f"{item['name']} · {money(item['price'])} / {'người' if item['unit'] == 'person' else 'đơn'}",
            False, "check",
        )
    if not services:
        wrapped_label(panel, "Chưa có dịch vụ bổ sung.", style="Muted.TLabel")
    return selected


def booking_dialog(app, departure_code):
    return app.show_booking(departure_code)


def overview_line(parent, captions):
    """A compact, readable ledger above the working list and selected record."""
    strip = ttk.Frame(parent, style="Card.TFrame", padding=(14, 6))
    strip.pack(fill="x", pady=(0, 12))
    values = []
    for index, caption in enumerate(captions):
        box = ttk.Frame(strip, style="Surface.TFrame")
        box.grid(row=0, column=index, sticky="new", padx=(0, 12))
        strip.columnconfigure(index, weight=1, uniform="order-summary")
        value = wrapped_label(box, "0", style="Surface.TLabel", foreground=PRIMARY,
                              font=("Segoe UI", 15, "bold"))
        wrapped_label(box, caption, style="Surface.TLabel", foreground=MUTED)
        values.append(value)
    return values


def order_filters(parent, with_search=True):
    """Keep search and status within one toolbar, wrapping at desktop text sizes."""
    panel = ttk.Frame(parent, style="Card.TFrame", padding=(12, 6))
    panel.pack(fill="x", pady=(0, 10))
    if with_search:
        query = field(panel, "Tìm mã đơn, tên khách hoặc đợt")
        status = field(panel, "Trạng thái", choices=["Tất cả", "Hiệu lực", "Chờ hủy", "Đã hủy", "Chờ giảm"])
        query.master.pack_forget()
        status.master.pack_forget()
        def fit(event):
            narrow = event.width < 650
            query.master.grid(row=0, column=0, sticky="ew", padx=(0, 0 if narrow else 16))
            status.master.grid(row=int(narrow), column=0 if narrow else 1, sticky="ew")
            panel.columnconfigure(0, weight=3)
            panel.columnconfigure(1, weight=0 if narrow else 1)
        panel.bind("<Configure>", fit)
        return panel, query, status
    status = field(panel, "Danh sách yêu cầu", choices=["Chờ duyệt", "Đã xử lý", "Giảm khách", "Giảm đã xử lý"])
    return panel, None, status


def order_workspace(page):
    page.selected_code = None
    page.draft = None
    page.restoring_selection = False
    page.workspace = ttk.Frame(page)
    page.workspace.pack(fill="both", expand=True)
    page.workspace.columnconfigure(0, weight=1, uniform="orders")
    page.workspace.columnconfigure(1, weight=2, uniform="orders")
    page.list_panel = ttk.Frame(page.workspace)
    page.list_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
    page.table = RecordList(page.list_panel, page.details, height=410)
    page.table.pack(fill="both", expand=True)
    page.detail_card = ttk.Frame(page.workspace, padding=16, style="Card.TFrame")
    page.detail_card.grid(row=0, column=1, sticky="new")
    page.detail_panel = ttk.Frame(page.detail_card, style="Surface.TFrame")
    page.detail_panel.pack(fill="x")
    page.compact = None
    page.detail_mode = False
    page.list_return = ttk.Button(page.detail_card, text="‹ Danh sách", command=lambda: show_order_list(page))
    page.list_return.pack(before=page.detail_panel, anchor="w", pady=(0, 12))
    page.show_order_list = lambda: show_order_list(page)
    page.open_order_detail = lambda: open_order_detail(page)
    page.bind("<Configure>", lambda event: layout_orders(page, event.width), add="+")
    page.table.on_select = lambda: choose_order(page)
    page.table.on_activate = lambda: open_order_detail(page) if page.selected_code else None
    page.open_selected = ttk.Button(page.list_panel, text="Mở đơn đã chọn", state="disabled", command=lambda: open_order_detail(page) if page.selected_code else None)
    page.open_selected.pack(before=page.table, anchor="w", pady=(0, 8))


def wrap_order_actions(panel):
    controls = list(panel.winfo_children())
    last = [None]
    def fit(event):
        width = event.width
        if width == last[0]:
            return
        last[0] = width
        for child in controls:
            child.pack_forget()
            child.grid_forget()
        row, used, col = 0, 0, 0
        for child in controls:
            required = child.winfo_reqwidth() + 8
            if used and used + required > width:
                row, used, col = row + 1, 0, 0
            child.grid(row=row, column=col, sticky="w", padx=(0, 6), pady=3)
            used += required
            col += 1
    panel.bind("<Configure>", fit, add="+")


def layout_orders(page, width):
    compact = width < 860
    if compact == page.compact:
        return
    page.compact = compact
    render_order_layout(page)


def render_order_layout(page):
    if page.compact:
        page.workspace.columnconfigure(0, weight=1, uniform="")
        page.workspace.columnconfigure(1, weight=0, uniform="")
        page.list_panel.grid_remove()
        page.detail_card.grid_remove()
        target = page.detail_card if page.detail_mode else page.list_panel
        target.grid(row=0, column=0, sticky="new", padx=0)
        page.list_return.pack(before=page.detail_panel, anchor="w", pady=(0, 12))
    else:
        page.workspace.columnconfigure(0, weight=1, uniform="orders")
        page.workspace.columnconfigure(1, weight=2, uniform="orders")
        page.list_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        page.detail_card.grid(row=0, column=1, sticky="new", padx=0)
        page.list_return.pack_forget()


def show_order_list(page, *, focus=True):
    page.detail_mode = False
    render_order_layout(page)
    viewport = getattr(page.app, "viewport", None)
    if viewport is not None:
        viewport.yview_moveto(0)
    if focus:
        page.table.canvas.focus_set()


def open_order_detail(page):
    page.detail_mode = True
    render_order_layout(page)
    viewport = getattr(page.app, "viewport", None)
    if viewport is not None:
        viewport.yview_moveto(0)


def choose_order(page):
    # Returning to the selected record keeps the exact draft and focused fields.
    code = page.table.selected() if page.table.rows else None
    if page.draft is None or code != page.selected_code:
        page.details()


def may_leave(page):
    if page.draft is None or not page.draft.winfo_exists() or not page.draft.has_changes():
        return True
    return messagebox.askyesno(
        "Đang soạn thay đổi", "Bỏ nội dung chưa lưu để tiếp tục?", parent=page.app.root
    )


def select_order(page):
    if page.restoring_selection:
        return False
    code = page.table.selected() if page.table.rows else None
    if page.draft is not None and not page.can_leave():
        page.restoring_selection = True
        page.table.select(page.selected_code, focus=False)
        page.restoring_selection = False
        return False
    page.draft = None
    page.selected_code = code
    page.open_selected.configure(state="normal" if code is not None else "disabled")
    for child in page.detail_panel.winfo_children():
        child.destroy()
    if code is None:
        wrapped_label(page.detail_panel, "Chưa có đơn trong danh sách này.", style="Muted.TLabel")
        return False
    return True


def order_heading(parent, record, departure):
    status = ("Chờ duyệt hủy" if record["cancel_request"] else "Chờ duyệt giảm"
              if record.get("reduction_request") else STATUS[record["status"]])
    tone = "warning" if record["cancel_request"] or record.get("reduction_request") else "danger" if record["status"] == "cancelled" else "success"
    status_badge(parent, status, tone).pack(anchor="w", pady=(0, 8))
    wrapped_label(parent, f"Đơn {record['code']} · {len(record['passengers'])} hành khách", foreground=MUTED)
    wrapped_label(parent, departure["tour_name"], font=("Segoe UI", 14, "bold"))
    when = datetime.fromisoformat(departure["starts_at"])
    wrapped_label(parent, f"{when:%d/%m/%Y lúc %H:%M} · {departure['code']}", foreground=MUTED)
    wrapped_label(parent, money(record["total"]), font=("Segoe UI", 17, "bold"), foreground=PRIMARY)
    wrapped_label(parent, f"{record['contact']['name']} · {record['contact']['phone']}", font=("Segoe UI", 10, "bold"))
    wrapped_label(parent, record['contact']['email'], foreground=MUTED)
    ttk.Separator(parent).pack(fill="x", pady=(8, 2))


def order_sections(parent, record, departure=None):
    notebook = ttk.Notebook(parent)
    notebook.pack(fill="x", pady=12)
    notebook.configure(style="Order.TNotebook")
    ttk.Style(parent).configure("Order.TNotebook.Tab", padding=(5, 8))
    for title in ("Hành khách", "Dịch vụ", "Lịch sử"):
        page = ttk.Frame(notebook, padding=12, style="Surface.TFrame")
        notebook.add(page, text=title)
        if title == "Hành khách":
            table = DataTable(page, [("name", "Hành khách"), ("birth", "Ngày sinh"),
                                    ("age", "Tuổi"), ("price", "Giá chốt")], height=min(8, max(2, len(record["passengers"]))))
            for key, width in (("name", 176), ("birth", 120), ("age", 116), ("price", 134)):
                table.tree.column(key, width=width, stretch=key in ("name", "price"))
            table.pack(fill="x")
            table.fill((str(i), (p["name"], p["birth_date"], passenger_age_label(p["age"]), money(p["price"])))
                       for i, p in enumerate(record["passengers"]))
            summary = wrapped_label(page, "", foreground=PRIMARY)

            def show_person(_event=None):
                selection = table.tree.selection()
                if selection:
                    person = record["passengers"][int(selection[0])]
                    summary.configure(text=f"{person['name']} · {person['birth_date']} · "
                                           f"{passenger_age_label(person['age'])} · {money(person['price'])}")

            table.tree.bind("<<TreeviewSelect>>", show_person)
            if record["passengers"]:
                table.tree.selection_set("0")
                table.tree.focus("0")
                show_person()
        elif title == "Dịch vụ":
            for item in record["services"]:
                wrapped_label(page, item["name"], font=("Segoe UI", 11, "bold"))
                unit = "người" if item["unit"] == "person" else "đơn"
                wrapped_label(page, f"{item['quantity']} {unit} × {money(item['price'])} = {money(item['total'])}", foreground=MUTED)
                ttk.Separator(page).pack(fill="x", pady=6)
            if not record["services"]:
                wrapped_label(page, "Đơn chỉ gồm tiền vé.", foreground=MUTED)
        else:
            actions = {"cancel_approved": "Chấp thuận hủy", "cancel_rejected": "Từ chối hủy",
                       "departure_cancelled": "Hủy đợt", "amended": "Điều chỉnh đơn"}
            actions.update(cancel_expired="Hết hạn yêu cầu hủy", direct_cancelled="Admin hủy trực tiếp",
                           reduction_approved="Đã giảm khách", reduction_rejected="Từ chối giảm khách",
                           reduction_invalidated="Yêu cầu giảm hết hiệu lực")
            history = list(record["history"])
            if record["cancel_request"]:
                history.append(dict(action="cancel_requested", reason=record["cancel_request"],
                                    at=record.get("cancel_requested_at", "")))
            actions["cancel_requested"] = "Khách yêu cầu hủy"
            for item in sorted(history, key=lambda h: h.get("at", "")):
                row = ttk.Frame(page, style="Surface.TFrame")
                row.pack(fill="x", pady=(0, 12))
                wrapped_label(row, "●  " + actions.get(item.get("action"), "Điều chỉnh"),
                              foreground=PRIMARY, font=("Segoe UI", 10, "bold"))
                timestamp = item.get("at", "")
                try:
                    timestamp = datetime.fromisoformat(timestamp).strftime("%d/%m/%Y · %H:%M")
                except ValueError:
                    pass
                actor = item.get("actor") or ""
                wrapped_label(row, timestamp + (" · " + actor if actor else ""), foreground=MUTED)
                if item.get("request"):
                    request = item["request"]
                    if isinstance(request, dict):
                        request = f"{len(request['ids'])} khách · {request['reason']}"
                    wrapped_label(row, "Khách đề nghị · " + request, foreground=MUTED)
                if "previous_total" in item:
                    wrapped_label(row, "Trước thay đổi · " + money(item["previous_total"]))
                if isinstance(item.get("after"), dict):
                    wrapped_label(row, f"Còn {item['after']['count']} khách · {money(item['after']['total'])}")
                wrapped_label(row, item.get("reason", ""))
            if not history:
                wrapped_label(page, "Chưa có thay đổi được ghi nhận.", foreground=MUTED)
    if departure is not None:
        program = ttk.Frame(notebook, padding=12, style="Surface.TFrame")
        notebook.add(program, text="Chương trình")
        snapshot = departure.get("snapshot")
        if snapshot:
            wrapped_label(program, "Chương trình đã chốt của đợt " + departure["code"],
                          foreground=PRIMARY, font=("Segoe UI", 10, "bold"))
            wrapped_label(program, "Theo bản chốt khi có đơn, tách khỏi lịch trình mẫu đang chỉnh sửa.",
                          foreground=MUTED)
            for day in snapshot["itinerary"]:
                wrapped_label(program, f"Ngày {day['day']}", font=("Segoe UI", 11, "bold"))
                for activity in day["activities"]:
                    wrapped_label(program, f"{activity['start']} – {activity['end']} · {activity['place']}")
                    wrapped_label(program, activity["description"], foreground=MUTED)
        else:
            wrapped_label(program, "Không có bản chốt chương trình của đợt này.", foreground=MUTED)
    return notebook


def order_navigation(page):
    tabs = getattr(page, "tabs", None)
    tab = tabs.index(tabs.select()) if tabs is not None and tabs.winfo_exists() and tabs.select() else 0
    return dict(status=page.applied_status, code=page.selected_code, detail=page.detail_mode, tab=tab)


def restore_order_navigation(page, state):
    page.status_filter.set(state.get("status", page.status_filter.cget("values")[0]))
    page.refresh()
    code = state.get("code")
    if code in page.records:
        page.table.select(code, focus=False)
        if state.get("detail"):
            open_order_detail(page)
        tabs = getattr(page, "tabs", None)
        if tabs is not None and state.get("tab", 0) < len(tabs.tabs()):
            tabs.select(state.get("tab", 0))


class BookingView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self.departure_filter = None
        bar = header(self, "Đơn đăng ký", "Chọn đơn để chuẩn bị khách, bổ sung dịch vụ và theo dõi xử lý.")
        ttk.Button(bar, text="Đăng ký khách", style="Primary.TButton",
                   command=app.show_booking).pack(side="left")
        ttk.Button(bar, text="Tất cả đơn", command=self.show_all_orders).pack(side="right")
        self.summary_values = overview_line(self, ("Đơn trong danh sách", "Khách còn hiệu lực", "Giá trị đơn hiệu lực"))
        self.filter_panel, self.query, self.status_filter = order_filters(self)
        order_workspace(self)
        self.query.bind("<KeyRelease>", lambda event: self.refresh())
        self.status_filter.bind("<<ComboboxSelected>>", lambda event: self.refresh())
        self.scope_note = ttk.Label(self.list_panel, style="Muted.TLabel", wraplength=300)
        self.scope_note.pack(before=self.table, anchor="w", fill="x", pady=(0, 6))
        self.applied_status = self.status_filter.get()
        self.applied_query = ""
        self.refresh()
        show_order_list(self, focus=False)

    def can_leave(self):
        return may_leave(self)

    def navigation_state(self):
        return dict(order_navigation(self), query=self.applied_query, departure=self.departure_filter)

    def restore_navigation(self, state):
        self.departure_filter = state.get("departure")
        self.query.delete(0, "end")
        self.query.insert(0, state.get("query", ""))
        restore_order_navigation(self, state)

    def show_all_orders(self):
        if self.departure_filter is not None or self.query.get() or self.status_filter.get() != "Tất cả":
            if not self.can_leave():
                return
            self.draft = None
            self.departure_filter = None
            self.query.delete(0, "end")
            self.status_filter.current(0)
            self.refresh()
        show_order_list(self)


    def select_departure(self, code):
        if self.can_leave():
            self.draft = None
            self.departure_filter = code
            self.refresh()

    def select_booking(self, code):
        self.table.select(code, focus=False, align_top=True)
        if code in self.records:
            open_order_detail(self)

    def refresh(self):
        if not self.can_leave():
            self.status_filter.set(self.applied_status)
            self.query.delete(0, "end")
            self.query.insert(0, self.applied_query)
            return
        self.draft = None
        self.applied_status = self.status_filter.get()
        self.applied_query = self.query.get()
        query = self.applied_query.strip().casefold()
        self.departures = {r["code"]: r for r in self.app.service.search()}
        rows = [r for r in self.app.service.list_bookings()
                if (not self.departure_filter or r["departure_code"] == self.departure_filter)
                and query in f"{r['code']} {r['contact']['name']} {r['departure_code']}".casefold()]
        state = self.status_filter.get()
        if state == "Chờ hủy":
            rows = [r for r in rows if r["cancel_request"]]
        elif state == "Chờ giảm":
            rows = [r for r in rows if r.get("reduction_request")]
        elif state == "Hiệu lực":
            rows = [r for r in rows if r["status"] == "confirmed" and not r["cancel_request"]]
        elif state == "Đã hủy":
            rows = [r for r in rows if r["status"] == "cancelled"]
        self.records = {r["code"]: r for r in rows}
        active = [row for row in rows if row['status'] == 'confirmed']
        for label, value in zip(self.summary_values, (len(rows), sum(len(row['passengers']) for row in active),
                                                      money(sum(row['total'] for row in active)))):
            label.configure(text=str(value))
        scope = f"Đợt {self.departure_filter}" if self.departure_filter else "Tất cả đợt"
        hint = " · Chọn “Tất cả đơn” để bỏ lọc." if not rows and (self.departure_filter or query or state != "Tất cả") else ""
        self.scope_note.configure(text=f"{scope} · {len(rows)} đơn{hint}")
        self.table.fill(
            (r["code"], r["contact"]["name"],
             f"{r['code']} · {len(r['passengers'])} khách · {money(r['total'])}",
             f"{'Chờ duyệt hủy' if r['cancel_request'] else 'Chờ duyệt giảm' if r.get('reduction_request') else STATUS[r['status']]} · {r['departure_code']}")
            for r in rows
        )
        if not rows:
            self.details()
            show_order_list(self, focus=False)

    def details(self):
        if not select_order(self):
            return
        record = self.records[self.selected_code]
        departure = self.departures[record["departure_code"]]
        order_heading(self.detail_panel, record, departure)
        available = (record["status"] == "confirmed" and not record["cancel_request"]
                     and datetime.fromisoformat(departure["starts_at"]) > self.app.service.now())
        actions = ttk.Frame(self.detail_panel, style="Surface.TFrame")
        actions.pack(fill="x", pady=6)
        if self.app.session.role == "Admin" and record["status"] == "confirmed" and datetime.fromisoformat(departure["starts_at"]) > self.app.service.now():
            self.cancel_order_button = button(actions, "Hủy đơn", lambda: self.direct_cancel(record))
            self.cancel_order_button.configure(style="Danger.TButton")
        if record.get("reduction_request"):
            wrapped_label(actions, "Đang chờ Admin duyệt giảm hành khách.", foreground=WARNING)
        elif available:
            if len(record["passengers"]) > 1:
                button(actions, "Giảm hành khách", lambda: self.reduce(record))
            button(actions, "Điều chỉnh đơn", lambda: self.app.guard(self.amend), True)
            button(actions, "Yêu cầu hủy", lambda: self.app.guard(self.request))
        elif record["cancel_request"]:
            wrapped_label(actions, "Đơn đang chờ xử lý yêu cầu hủy.", foreground=WARNING)
        elif record["status"] == "cancelled":
            wrapped_label(actions, "Đơn đã hủy. Thông tin được giữ để tra cứu lịch sử.", foreground=MUTED)
        else:
            wrapped_label(actions, "Đã đến giờ khởi hành. Đơn không thể điều chỉnh hoặc hủy.", foreground=WARNING)
        wrap_order_actions(actions)
        self.tabs = order_sections(self.detail_panel, record, departure)

    def amend(self):
        if self.draft is not None and not self.can_leave():
            return self.draft
        self.draft = None
        record = self.records[self.selected_code]
        expected_version = record.get("version", 0)
        departure = self.departures[record["departure_code"]]
        self.details()
        self.tabs.pack_forget()
        panel = ttk.Frame(self.detail_panel, style="Surface.TFrame")
        panel.pack(before=self.detail_panel.winfo_children()[0], fill="x", pady=8)
        self.draft = panel
        panel.passengers = []
        wrapped_label(panel, "Bổ sung hành khách", font=("Segoe UI", 12, "bold"))
        panel.person_name = field(panel, "Họ tên hành khách")
        panel.person_birth = field(panel, "Ngày sinh · YYYY-MM-DD", "", "birth")
        rows = ttk.Frame(panel)
        panel.error = wrapped_label(panel, "", foreground=DANGER)

        def draw_people():
            for child in rows.winfo_children():
                child.destroy()
            for index, person in enumerate(panel.passengers):
                row = ttk.Frame(rows)
                row.pack(fill="x")
                ttk.Button(row, text="Bỏ", command=lambda i=index: remove_person(i)).pack(side="right")
                wrapped_label(row, f"{person['name']} · {person['birth_date']}")

        def remove_person(index):
            panel.passengers.pop(index)
            draw_people()

        def add_person():
            name = panel.person_name.get().strip()
            try:
                birth = panel.person_birth.get_date()
            except ValueError:
                panel.person_birth.focus_set()
                panel.error.configure(text="Nhập hoặc chọn ngày sinh hành khách.")
                return
            if not name or birth > self.app.service.now().date():
                panel.error.configure(text="Điền tên và ngày sinh hợp lệ.")
                return
            panel.passengers.append(dict(name=name, birth_date=birth.isoformat()))
            panel.person_name.delete(0, "end")
            panel.person_birth.delete(0, "end")
            panel.error.configure(text="")
            draw_people()

        panel.add_button = ttk.Button(panel, text="Thêm vào danh sách", command=add_person)
        panel.add_button.pack(anchor="w", pady=4)
        rows.pack(fill="x")
        panel.person_name.bind("<Return>", lambda event: add_person())
        choices = service_choices(
            panel, [s for s in departure.get("services", [])
                    if s["code"] not in {old["code"] for old in record["services"]}],
            "Dịch vụ muốn bổ sung",
        )
        remove_people, remove_services = {}, {}
        reason = None
        if self.app.session.role == "Admin":
            reductions = ttk.Frame(panel)
            def toggle_reductions():
                if reductions.winfo_manager():
                    reductions.pack_forget()
                else:
                    reductions.pack(fill="x", pady=8)
            ttk.Button(panel, text="Giảm khách hoặc dịch vụ…", command=toggle_reductions).pack(anchor="w", pady=8)
            for index, person in enumerate(record["passengers"]):
                remove_people[index] = field(reductions, f"Giảm {person['name']}", False, "check")
            for item in record["services"]:
                remove_services[item["code"]] = field(reductions, f"Giảm {item['name']}", False, "check")
            reason = field(reductions, "Lý do điều chỉnh hoặc giảm")
            wrapped_label(reductions, "Bổ sung và giảm hành khách cần lưu thành từng thao tác riêng. Giảm toàn bộ phải dùng hủy đơn.", foreground=MUTED)
        panel.has_changes = lambda: bool(
            panel.passengers or panel.person_name.get().strip()
            or panel.person_birth.get().strip()
            or any(w.get() for w in choices.values())
            or any(w.get() for w in remove_people.values())
            or any(w.get() for w in remove_services.values())
            or (reason is not None and reason.get().strip())
        )

        def save():
            if panel.person_name.get().strip():
                add_person()
                if panel.person_name.get().strip():
                    return
            try:
                if panel.passengers and any(w.get() for w in remove_people.values()):
                    raise ValueError("Hãy lưu bổ sung và giảm hành khách thành từng thao tác riêng.")
                removed_indices = [i for i, w in remove_people.items() if w.get()]
                removed_codes = [key for key, w in remove_services.items() if w.get()]
                added_codes = [key for key, w in choices.items() if w.get()]
                removed_names = [record["passengers"][i]["name"] for i in removed_indices]
                removed_extras = [s["name"] for s in record["services"] if s["code"] in removed_codes]
                if removed_names or removed_extras:
                    if len(removed_names) >= len(record["passengers"]):
                        raise ValueError("Muốn giảm toàn bộ hành khách, hãy dùng chức năng hủy đơn.")
                    if reason is None or not reason.get().strip():
                        raise ValueError("Nhập lý do điều chỉnh hoặc giảm trước khi lưu.")
                    # Cùng phép báo giá với amend_booking. Không tính lại tuổi và giá của người được giữ.
                    retained = [p for i, p in enumerate(record["passengers"]) if i not in removed_indices]
                    selected = [s["code"] for s in record["services"] if s["code"] not in removed_codes]
                    preview = self.app.service._quote(departure, departure["snapshot"], panel.passengers,
                                                      selected + added_codes, record["code"], retained=retained)
                    text = (f"Điều chỉnh đơn {record['code']} · {record['contact']['name']}?\n"
                            f"Trước · {len(record['passengers'])} khách · {money(record['total'])}\n"
                            f"Sau · {len(preview['passengers'])} khách · {money(preview['total'])}\n"
                            f"Khách giảm · {', '.join(removed_names) or 'Không có'}\n"
                            f"Dịch vụ bỏ · {', '.join(removed_extras) or 'Giữ nguyên'}\n"
                            f"Bổ sung · {len(panel.passengers)} khách · {len(added_codes)} dịch vụ\n"
                            "Giá trị giảm không phải số tiền hoàn lại.")
                    if not messagebox.askyesno("Xem lại phần giảm", text, parent=self.app.root, default="no"):
                        return
                self.app.service.amend_booking(
                    record["code"], add_passengers=panel.passengers,
                    add_service_codes=added_codes, remove_passenger_indices=removed_indices,
                    remove_service_codes=removed_codes,
                    reason=reason.get() if reason is not None else "",
                    expected_version=expected_version,
                )
                self.draft = None
                self.refresh()
                if hasattr(self.app, "toast"):
                    self.app.toast(f"Đã điều chỉnh đơn {record['code']}")
            except BookingConflict as exc:
                panel.error.configure(text=error_text(exc))
                panel.reload_button.pack(anchor="w", pady=4)
            except (ValueError, KeyError, TypeError, OSError) as exc:
                panel.error.configure(text=error_text(exc))

        actions = ttk.Frame(panel)
        actions.pack(before=panel.winfo_children()[0], fill="x", pady=6)
        panel.save_button = button(actions, "Lưu điều chỉnh", save, True)
        button(actions, "Bỏ chỉnh sửa", self.cancel_draft)
        panel.reload_button = ttk.Button(panel, text="Tải lại đơn mới nhất…", command=self.refresh)
        panel.reason = reason
        panel.remove_people = remove_people
        panel.remove_services = remove_services
        panel.person_name.focus_set()
        return panel

    def cancel_draft(self):
        if self.can_leave():
            self.draft = None
            self.details()

    def direct_cancel(self, record):
        def confirm(reason):
            if not messagebox.askyesno(
                "Hủy đơn", f"Hủy đơn {record['code']} · {record['contact']['name']}?\n"
                f"Giải phóng {len(record['passengers'])} chỗ của đợt {record['departure_code']}.\n"
                f"Giá trị đơn {money(record['total'])}. Đây không phải xác nhận hoàn tiền.",
                parent=self.app.root, default="no"
            ):
                return False
            self.app.service.direct_cancel(record["code"], reason, record.get("version", 0))
            self.app.toast("Đã hủy đơn " + record["code"])
        return reason_dialog(self.app, "Hủy trực tiếp đơn " + record["code"], confirm)

    def reduce(self, record):
        if not self.can_leave():
            return
        self.draft = None
        self.details()
        self.tabs.pack_forget()
        panel = self.draft = ttk.Frame(self.detail_panel, padding=12, style="Card.TFrame")
        panel.pack(fill="x", pady=8)
        people = record["passengers"]
        wrapped_label(panel, f"{record['code']} · {len(people)} khách · Đã xác nhận", font=("Segoe UI", 12, "bold"))
        choices = panel.choices = []
        panel.has_changes = lambda: any(w.get() for w in choices)
        summary = ttk.Frame(panel)
        totals = [ttk.Label(summary, style="SurfaceTitle.TLabel", padding=10) for _ in range(2)]
        for label in totals:
            label.pack(side="left", fill="x", expand=True)
        def indices():
            return [i for i, w in enumerate(choices) if w.get()]

        def preview():
            selected = indices()
            for i, w in enumerate(choices):
                w.master.configure(style="Card.TFrame" if i in selected else "Surface.TFrame")
            valid = 0 < len(selected) < len(people)
            panel.next_button.configure(state="normal" if valid else "disabled",
                                        text=f"Tiếp tục gửi yêu cầu giảm {len(selected)} khách")
            totals[0].configure(text=f"Còn {len(people)-len(selected)}/{len(people)} khách")
            totals[1].configure(text="Vé · " + money(sum(people[i]["price"] for i in selected)))
            if not valid:
                details.configure(text="Hãy chọn khách cần giảm." if not selected else "Để giảm toàn bộ, hãy yêu cầu hủy đơn.")
                return
            amount = reduction_amount(record, selected)
            details.configure(text=f"Dịch vụ theo người · {money(amount['services'])}    Tổng giảm · {money(amount['total'])}")

        def review():
            selected = indices()
            amount = reduction_amount(record, selected)
            names = ", ".join(people[i]["name"] for i in selected)
            self.draft = None
            panel.pack_forget()

            def restore_selection():
                current = next((row for row in self.app.service.list_bookings() if row["code"] == record["code"]), None)
                if (current is None or current.get("version", 0) != record.get("version", 0)
                        or current["status"] != "confirmed" or current.get("cancel_request")
                        or current.get("reduction_request")):
                    panel.destroy()
                    self.refresh()
                    self.app.toast("Đơn đã thay đổi. Hãy chọn lại hành khách từ dữ liệu mới nhất.")
                    return
                self.draft = panel
                panel.pack(fill="x", pady=8)

            def submit(reason):
                self.app.service.request_reduction(record["code"], selected, reason, record.get("version", 0))
                panel.destroy()
                self.app.toast("Đã gửi yêu cầu giảm khách.")
            form = reason_dialog(self.app, f"Giảm {names} · Còn {amount['remaining']} khách · Giảm {money(amount['total'])}",
                                 submit, on_back=restore_selection)
            form.save_button.configure(text="Gửi yêu cầu giảm")
            wrapped_label(form, "Giá trị giảm không phải số tiền hoàn lại.")

        for person in people:
            row = ttk.Frame(panel, style="Surface.TFrame", padding=6)
            row.pack(fill="x", pady=2)
            ttk.Label(row, text=money(person["price"]), style="Surface.TLabel").pack(side="right")
            choice = field(row, person["name"], False, "check")
            choice.configure(command=preview)
            choices.append(choice)
        def clear():
            for choice in choices:
                choice.value.set(False)
            preview()
        ttk.Button(panel, text="Bỏ chọn tất cả", command=clear).pack(anchor="w")
        summary.pack(fill="x", pady=6)
        details = wrapped_label(panel, "")
        wrapped_label(panel, "Giá trị giảm không phải số tiền hoàn lại.", foreground=MUTED)
        actions = ttk.Frame(panel)
        actions.pack(fill="x", pady=6)
        panel.next_button = button(actions, "Tiếp tục", review, True)
        button(actions, "Quay lại", self.cancel_draft)
        preview()
        return panel

    def request(self):
        code = self.selected_code
        expected_version = self.records[code].get("version", 0)

        def request(reason):
            result = self.app.service.request_cancel(code, reason, expected_version=expected_version)
            if hasattr(self.app, "toast"):
                self.app.toast(f"Đã tự động duyệt hủy · {code}" if result == "approved" else f"Đã gửi yêu cầu hủy · {code}")

        return reason_dialog(self.app, "Tạo yêu cầu hủy", request)


def reason_dialog(app, title, callback, on_back=None):
    owner = app.page
    if getattr(owner, "draft", None) is not None:
        if not owner.can_leave():
            return owner.draft
        owner.draft.destroy()
        owner.draft = None
        if hasattr(owner, "details"):
            owner.details()
    parent = getattr(owner, "detail_panel", None) or owner
    panel = ttk.Frame(parent, padding=(0, 6), style="Surface.TFrame")
    tabs = getattr(owner, "tabs", None)
    if tabs is not None and tabs.winfo_manager() == "pack":
        panel.pack(before=tabs, fill="x", pady=8)
    else:
        panel.pack(fill="x", pady=8)
    wrapped_label(panel, title, font=("Segoe UI", 12, "bold"))
    panel.reason = field(panel, "Lý do xử lý *")
    panel.error = wrapped_label(panel, "", foreground=DANGER)
    panel.has_changes = lambda: bool(panel.reason.get().strip())
    if hasattr(owner, "draft"):
        owner.draft = panel
    actions = ttk.Frame(panel)
    actions.pack(fill="x")

    panel.processing = False

    def save():
        if panel.processing:
            return
        original_label = panel.save_button.cget("text")
        panel.processing = True
        panel.save_button.configure(state="disabled", text="Đang xử lý…")
        panel.update_idletasks()
        try:
            if not panel.reason.get().strip():
                raise ValueError("Nhập lý do xử lý trước khi xác nhận.")
            result = callback(panel.reason.get())
            if result is False:
                return
            if hasattr(owner, "draft"):
                owner.draft = None
            panel.destroy()
            app.refresh()
        except BookingConflict as exc:
            panel.error.configure(text=error_text(exc))
            panel.reload_button.pack(anchor="w", pady=4)
        except (ValueError, KeyError, TypeError, OSError) as exc:
            panel.error.configure(text=error_text(exc))
        finally:
            panel.processing = False
            if panel.winfo_exists():
                panel.save_button.configure(state="normal", text=original_label)

    def cancel():
        if hasattr(owner, "can_leave") and not owner.can_leave():
            return
        if hasattr(owner, "draft"):
            owner.draft = None
        panel.destroy()
        if on_back is not None:
            on_back()
        elif tabs is not None and tabs.winfo_exists() and not tabs.winfo_manager():
            owner.details()

    panel.save_button = button(actions, "Xác nhận xử lý", save, True)
    if title == "Chấp thuận hủy":
        panel.save_button.configure(style="Danger.TButton")
    button(actions, "Quay lại", cancel)
    panel.reload_button = ttk.Button(panel, text="Tải lại đơn mới nhất…", command=owner.refresh)
    panel.reason.focus_set()
    return panel


def request_priority(departure, now):
    seconds = (datetime.fromisoformat(departure["starts_at"]) - now).total_seconds()
    if seconds <= 0:
        return "Đã tới giờ đi"
    if seconds <= 86400:
        return "Sắp đi trong 24 giờ"
    return "Chờ duyệt"


def latest_decision(record):
    if record.get("cancel_request"):
        return None
    # History is appended in transaction order, including events sharing a timestamp.
    for event in reversed(record["history"]):
        action = event.get("action")
        if action in ("cancel_approved", "cancel_rejected", "cancel_expired"):
            return event
        if action in ("direct_cancelled", "departure_cancelled") and event.get("request"):
            return event
    return None


def decision_label(decision):
    return {"cancel_approved": "Đã duyệt hủy", "cancel_rejected": "Đã từ chối",
            "cancel_expired": "Hết hạn", "direct_cancelled": "Admin đã hủy đơn",
            "departure_cancelled": "Đã hủy đợt"}[decision["action"]]


REDUCTION_LABELS = {"reduction_approved": "Đã duyệt giảm", "reduction_rejected": "Đã từ chối giảm",
                    "reduction_invalidated": "Yêu cầu giảm hết hiệu lực"}


def latest_reduction_decision(record):
    return next((event for event in reversed(record["history"])
                 if event.get("action") in REDUCTION_LABELS), None)


class CancellationView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        header(self, "Hủy và giảm khách", "Ưu tiên yêu cầu sắp khởi hành, xem tác động rồi ghi quyết định.")
        self.summary_values = overview_line(self, ("Chờ duyệt hủy", "Chờ duyệt giảm", "Yêu cầu sắp đi trong 24 giờ"))
        self.filter_panel, _, self.status_filter = order_filters(self, with_search=False)
        self.queue_actions = ttk.Frame(self.filter_panel, style="Surface.TFrame")
        self.status_filter.master.pack_forget()
        self.status_filter.master.grid(row=0, column=0, sticky="ew", padx=(0, 12))
        self.filter_panel.columnconfigure(0, weight=1)
        self.queue_actions.grid(row=0, column=1, sticky="sw", pady=(0, 5))
        self.pending_cancel = ttk.Button(self.queue_actions, text="Chờ hủy", command=lambda: self.choose_queue("Chờ duyệt"))
        self.pending_cancel.pack(side="left", padx=(0, 6))
        self.pending_reduce = ttk.Button(self.queue_actions, text="Chờ giảm", command=lambda: self.choose_queue("Giảm khách"))
        self.pending_reduce.pack(side="left")
        order_workspace(self)
        self.query = field(self.list_panel, "Tìm mã đơn, liên hệ hoặc đợt")
        self.query.master.pack(before=self.table, fill="x", pady=(0, 6))
        self.query.bind("<KeyRelease>", lambda event: self.refresh())
        self.queue_scope = wrapped_label(self.list_panel, "", foreground=MUTED)
        self.queue_scope.pack(before=self.table, fill="x", pady=(0, 6))
        self.status_filter.bind("<<ComboboxSelected>>", lambda event: self.refresh())
        self.applied_status = self.status_filter.get()
        self.applied_query = ""
        self.refresh()
        show_order_list(self, focus=False)

    def can_leave(self):
        return may_leave(self)

    def navigation_state(self):
        return dict(order_navigation(self), query=self.applied_query)

    def restore_navigation(self, state):
        self.query.delete(0, "end")
        self.query.insert(0, state.get("query", ""))
        restore_order_navigation(self, state)

    def choose_queue(self, status):
        if not self.can_leave():
            return
        self.draft = None
        self.status_filter.set(status)
        self.refresh()
        show_order_list(self)

    def select_booking(self, code):
        self.table.select(code, focus=False, align_top=True)
        if code in self.records:
            open_order_detail(self)

    def refresh(self):
        if not self.can_leave():
            self.status_filter.set(self.applied_status)
            self.query.delete(0, "end")
            self.query.insert(0, self.applied_query)
            return
        self.draft = None
        self.applied_status = self.status_filter.get()
        self.departures = {r["code"]: r for r in self.app.service.search()}
        all_orders = self.app.service.list_bookings()
        now = self.app.service.now()
        pending = [record for record in all_orders if record.get("cancel_request") or record.get("reduction_request")]
        cancellation_count = sum(bool(record.get("cancel_request")) for record in all_orders)
        reduction_count = sum(bool(record.get("reduction_request")) for record in all_orders)
        urgent_count = sum(0 < (datetime.fromisoformat(self.departures[record["departure_code"]]["starts_at"]) - now).total_seconds() <= 86400
                           for record in pending)
        for label, value in zip(self.summary_values, (cancellation_count, reduction_count, urgent_count)):
            label.configure(text=str(value))
        self.pending_cancel.configure(text=f"Chờ hủy · {cancellation_count}",
                                      style="Primary.TButton" if self.applied_status == "Chờ duyệt" else "TButton")
        self.pending_reduce.configure(text=f"Chờ giảm · {reduction_count}",
                                      style="Primary.TButton" if self.applied_status == "Giảm khách" else "TButton")
        if self.applied_status == "Giảm khách":
            rows = [r for r in all_orders if r.get("reduction_request")]
            rows.sort(key=lambda r: r["reduction_request"].get("at", ""))
        elif self.applied_status == "Giảm đã xử lý":
            rows = [r for r in all_orders if latest_reduction_decision(r)]
            rows.sort(key=lambda r: latest_reduction_decision(r).get("at", ""), reverse=True)
        elif self.applied_status == "Đã xử lý":
            rows = [r for r in all_orders if latest_decision(r)]
            rows.sort(key=lambda r: latest_decision(r).get("at", ""), reverse=True)
        else:
            rows = [r for r in all_orders if r["cancel_request"]]
            rows.sort(key=lambda r: self.departures[r["departure_code"]]["starts_at"])
        self.applied_query = self.query.get()
        term = self.applied_query.strip().casefold()
        rows = [record for record in rows if term in f"{record['code']} {record['contact']['name']} {record['departure_code']}".casefold()]
        self.records = {r["code"]: r for r in rows}
        self.queue_scope.configure(text=f"{self.applied_status} · {len(rows)} yêu cầu")
        cards = []
        for record in rows:
            departure = self.departures[record["departure_code"]]
            when = datetime.fromisoformat(departure["starts_at"])
            if self.applied_status == "Giảm đã xử lý":
                state = REDUCTION_LABELS[latest_reduction_decision(record)["action"]]
            else:
                decision = latest_decision(record) if self.applied_status == "Đã xử lý" else None
                state = decision_label(decision) if decision else request_priority(departure, now)
                if self.applied_status == "Giảm khách":
                    state = "Giảm khách · " + state
            cards.append((record["code"], record["contact"]["name"],
                          f"{departure['tour_name']}\n{when:%d/%m · %H:%M}",
                          f"{state} · {record['code']}"))
        self.table.fill(cards)
        if not rows:
            self.details()
            show_order_list(self, focus=False)

    def details(self):
        if not select_order(self):
            return
        record = self.records[self.selected_code]
        departure = self.departures[record["departure_code"]]
        order_heading(self.detail_panel, record, departure)
        if self.applied_status == "Giảm đã xử lý":
            event = latest_reduction_decision(record)
            request = event.get("request") or {}
            status_badge(self.detail_panel, REDUCTION_LABELS[event["action"]], "neutral").pack(anchor="w")
            wrapped_label(self.detail_panel, f"{event.get('at', '')} · {event.get('actor') or 'Hệ thống'}", foreground=MUTED)
            wrapped_label(self.detail_panel, "Khách đề nghị · " + request.get("reason", ""))
            amounts = request.get("amounts")
            if amounts:
                wrapped_label(self.detail_panel, f"{len(request.get('ids', []))} khách · Giá trị đề nghị giảm {money(amounts['total'])}")
            for key, title in (("before", "Trước xử lý"), ("after", "Sau xử lý")):
                value = event.get(key)
                if value:
                    wrapped_label(self.detail_panel, f"{title} · {value['count']} khách · {money(value['total'])}")
            wrapped_label(self.detail_panel, event.get("reason", ""))
            wrapped_label(self.detail_panel, "Giá trị giảm không phải số tiền hoàn lại.", foreground=MUTED)
            self.tabs = order_sections(self.detail_panel, record, departure)
            return
        if self.applied_status == "Giảm khách":
            request = record["reduction_request"]
            names = ", ".join(p["name"] for p in record["passengers"] if p.get("passenger_id") in request["ids"])
            amounts = request["amounts"]
            wrapped_label(self.detail_panel, f"Giảm {names} · Còn {amounts['remaining']} khách")
            wrapped_label(self.detail_panel, f"Vé {money(amounts['tickets'])} · Dịch vụ {money(amounts['services'])} · Tổng giảm {money(amounts['total'])}")
            wrapped_label(self.detail_panel, "Giá trị giảm không phải số tiền hoàn lại.")
            wrapped_label(self.detail_panel, request["reason"])
            if self.app.session.role == "Admin":
                actions = ttk.Frame(self.detail_panel)
                actions.pack(fill="x")
                button(actions, "Duyệt giảm", lambda: self.resolve_reduction(record, True), True)
                button(actions, "Từ chối", lambda: self.resolve_reduction(record, False))
            self.tabs = order_sections(self.detail_panel, record, departure)
            return
        viewing_pending = self.applied_status == "Chờ duyệt"
        decision = latest_decision(record)
        title = "Khách đề nghị" if viewing_pending else "Yêu cầu đã xử lý"
        wrapped_label(self.detail_panel, title, font=("Segoe UI", 11, "bold"))
        reason = record["cancel_request"] if viewing_pending else decision.get("request", "")
        wrapped_label(self.detail_panel, reason or "Không có lý do được ghi lại.", foreground=WARNING)
        occupied = len(record["passengers"]) if record["status"] == "confirmed" else 0
        wrapped_label(self.detail_panel, f"Đơn đang chiếm {occupied} chỗ · Chuyến còn {departure['remaining']}/{departure['capacity']} chỗ", foreground=MUTED)
        actions = ttk.Frame(self.detail_panel, style="Surface.TFrame")
        actions.pack(fill="x", pady=8)
        if not viewing_pending:
            label = decision_label(decision)
            status_badge(actions, label, "success" if decision["action"] == "cancel_approved" else "neutral").pack(anchor="w")
            wrapped_label(actions, decision.get("reason", ""))
        elif self.app.session.role == "Admin":
            future = datetime.fromisoformat(departure["starts_at"]) > self.app.service.now()
            approve = button(actions, "Duyệt hủy", lambda: self.app.guard(lambda: self.resolve(True)))
            approve.configure(style="Danger.TButton")
            reject = button(actions, "Từ chối", lambda: self.app.guard(lambda: self.resolve(False)))
            if not future:
                approve.configure(state="disabled")
                reject.configure(state="disabled")
                wrapped_label(self.detail_panel, "Đã đến giờ khởi hành. Yêu cầu này không thể xử lý tiếp.", foreground=WARNING)
        else:
            wrapped_label(actions, "Đang chờ Admin ghi quyết định.", foreground=MUTED)
        self.tabs = order_sections(self.detail_panel, record, departure)

    def show_detail(self, event=None):
        self.details()

    def resolve_reduction(self, record, approve):
        def decide(reason):
            request = record["reduction_request"]
            amount = request["amounts"]
            names = ", ".join(p["name"] for p in record["passengers"] if p.get("passenger_id") in request["ids"])
            prompt = (f"Duyệt giảm đơn {record['code']} · {record['contact']['name']}?\n"
                      f"Hành khách · {names}\n"
                      f"Giải phóng {len(request['ids'])} chỗ, còn {amount['remaining']} khách.\n"
                      f"Trước {money(record['total'])} → Sau {money(record['total'] - amount['total'])}.\n"
                      f"Giá trị giảm {money(amount['total'])}, không phải số tiền hoàn lại.")
            if approve and not messagebox.askyesno("Duyệt giảm khách", prompt, parent=self.app.root, default="no"):
                return False
            self.app.service.resolve_reduction(record["code"], approve, reason, record.get("version", 0))
            self.app.toast("Đã xử lý yêu cầu giảm khách.")
        return reason_dialog(self.app, "Duyệt giảm khách" if approve else "Từ chối giảm khách", decide)

    def resolve(self, approve):
        code = self.selected_code
        record = self.records[code]
        expected_version = record.get("version", 0)
        if self.applied_status != "Chờ duyệt" or not record["cancel_request"]:
            raise ValueError("Yêu cầu đã được xử lý. Hãy làm mới danh sách.")

        def decide(reason):
            if approve and not messagebox.askyesno(
                "Xác nhận duyệt hủy",
                f"Hủy đơn {code} · {record['contact']['name']}?\n"
                f"Giải phóng {len(record['passengers'])} chỗ của đợt {record['departure_code']}.\n"
                f"Giá trị đơn {money(record['total'])}. Đây không phải xác nhận hoàn tiền.",
                parent=self.app.root, default="no",
            ):
                return False
            before = next(d["remaining"] for d in self.app.service.search() if d["code"] == record["departure_code"])
            self.app.service.resolve_cancel(code, approve, reason, expected_version=expected_version)
            after = next(d["remaining"] for d in self.app.service.search() if d["code"] == record["departure_code"])
            if hasattr(self.app, "toast"):
                self.app.toast(f"Đã hủy đơn {code} · giải phóng {after - before} chỗ" if approve else f"Đã từ chối yêu cầu · {code}")
            return True

        return reason_dialog(self.app, "Chấp thuận hủy" if approve else "Từ chối hủy", decide)
