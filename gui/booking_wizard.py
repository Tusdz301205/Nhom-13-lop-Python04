"""Đăng ký hai bước, giữ thông tin khách và báo giá trong bản nháp."""
import re
from uuid import uuid4
from copy import deepcopy
from datetime import date, datetime
import tkinter as tk
from tkinter import ttk, messagebox
from gui.widgets import add_date_picker, field, money, header, button, error_text, wrapped_label
from gui.design import PRIMARY, MUTED, DANGER, SURFACE, SECONDARY, status_badge
from gui.record_list import RecordList
from gui.travel_images import travel_photo
from models.pricing import MIN_REPRESENTATIVE_AGE, passenger_age_label


class BookingWizard(ttk.Frame):
    def __init__(self, parent, app, departure_code=None):
        super().__init__(parent)
        self.app = app
        self.departure_code = departure_code
        self.passengers = []
        self.selected_services = {}
        self.displayed = None
        self.saved = False
        self.processing = False
        self.editing_index = None
        self.customer_id = None
        self._loaded_contact = ("", "", "")
        self.customer_records = []
        self.saved_passengers = []
        self.saved_passenger_choices = {}
        self.contact_passenger_index = None
        self.contact_added_passenger = False
        self.step = 0
        self.search_expanded = True
        header(self, "Đăng ký khách", "Chọn đúng chuyến, nhập thông tin đoàn và xác nhận giá trước khi giữ chỗ.")
        self.step_labels = []
        self.step_titles = ("Thông tin đăng ký", "Xác nhận")
        progress = ttk.Frame(self)
        progress.pack(fill="x", pady=(0, 8))
        for index, title in enumerate(self.step_titles):
            progress.columnconfigure(index, weight=1, uniform="step")
            marker = ttk.Button(progress, text=f"{index + 1}  {title}",
                                command=lambda i=index: self.return_to_step(i))
            marker.grid(row=0, column=index, sticky="ew", padx=(0, 6))
            self.step_labels.append(marker)
        self.section_navigation = ttk.Frame(self)
        self.section_navigation.pack(fill="x", pady=(0, 8))
        self.flow_total = ttk.Label(self.section_navigation, text="Chưa có hành khách", foreground=PRIMARY,
                                    font=("Segoe UI", 11, "bold"))
        self.flow_total.pack(side="right", padx=(8, 0))
        self.section_links = []
        for title, section in (("Liên hệ", "contact"), ("Hành khách", "people"), ("Dịch vụ & giá", "services")):
            link = ttk.Button(self.section_navigation, text=title,
                              command=lambda part=section: self.go_to_section(part))
            link.pack(side="left", padx=(0, 6))
            self.section_links.append(link)
        self.section_navigation.bind("<Configure>", self.fit_section_links)
        self.error = ttk.Label(self, foreground=DANGER, wraplength=600)
        self.error.pack(fill="x")
        self.body = ttk.Frame(self)
        self.body.pack(fill="both", expand=True)
        self.pages = [ttk.Frame(self.body) for _ in range(2)]
        self.choice_section = ttk.Frame(self.pages[0])
        self.choice_section.pack(fill="x", pady=(0, 12))
        self.people_section = ttk.Frame(self.pages[0])
        self.people_section.pack(fill="x", pady=(0, 12))
        self.services_section = ttk.Frame(self.pages[0])
        self.services_section.pack(fill="x")
        self.build_people()
        self.build_services([])
        self.build_choice()
        self.build_review()
        footer = ttk.Frame(self)
        footer.pack(before=self.body, fill="x", pady=(0, 8))
        self.back_button = button(footer, "Quay lại", self.back)
        self.save_button = button(footer, "Xem lại đăng ký", self.next, True)
        self.show_step(0)
        if departure_code and departure_code == self.departure_code and departure_code in self.records:
            self.collapse_search()
        self.escape_binding = self.winfo_toplevel().bind("<Escape>", self.escape, add="+")
        self.bind("<Destroy>", self.release_shortcut)
        self.person_name.bind("<Return>", lambda event: self.attempt(self.add_person))

    def escape(self, event):
        if event.widget.winfo_toplevel() == self.winfo_toplevel() and self.step and not self.saved:
            self.back()
            return "break"

    def fit_section_links(self, event=None):
        needed = self.flow_total.winfo_reqwidth() + sum(link.winfo_reqwidth() + 6 for link in self.section_links) + 16
        width = event.width if event is not None else self.section_navigation.winfo_width()
        if width < needed:
            self.flow_total.pack_configure(side="bottom", anchor="w", fill="x", padx=0, pady=(6, 0))
        else:
            self.flow_total.pack_configure(side="right", anchor="center", fill="none", padx=(8, 0), pady=0)

    def release_shortcut(self, event):
        if event.widget is self:
            self.winfo_toplevel().unbind("<Escape>", self.escape_binding)

    def can_leave(self):
        if self.saved or not (self.person_name.get().strip() or self.person_birth.get().strip() or self.passengers
                              or any(self.entries[k].get().strip() for k in ("name", "email", "phone"))
                              or any(option.get() for option in self.selected_services.values())):
            return True
        return messagebox.askyesno("Rời bản nháp", "Dữ liệu đăng ký đang được soạn. Bạn muốn rời bản nháp?", parent=self.app.root)

    def open_saved_order(self):
        code = self.entries["code"].get().strip()
        page = self.app.show("Đơn đăng ký")
        if page is not None:
            page.select_booking(code)

    def attempt(self, action):
        self.error.configure(text="")
        try:
            return action()
        except (ValueError, KeyError, TypeError, OSError) as exc:
            self.error.configure(text=error_text(exc))
            return False

    def build_choice(self):
        self.trip_strip = ttk.Frame(self.pages[0], padding=14, style="Card.TFrame")
        self.trip_strip.columnconfigure(1, weight=1)
        self.strip_photo = ttk.Label(self.trip_strip, style="Surface.TLabel")
        self.strip_photo.grid(row=0, column=0, rowspan=3, sticky="n", padx=(0, 12))
        self.strip_title = ttk.Label(self.trip_strip, style="SurfaceTitle.TLabel", justify="left")
        self.strip_title.grid(row=0, column=1, sticky="ew")
        self.strip_facts = ttk.Label(self.trip_strip, style="Surface.TLabel", justify="left")
        self.strip_facts.grid(row=1, column=1, sticky="ew", pady=4)
        actions = ttk.Frame(self.trip_strip, style="Surface.TFrame")
        actions.grid(row=2, column=1, sticky="ew")
        self.change_trip = ttk.Button(actions, text="Đổi chuyến", command=self.expand_search)
        self.change_trip.pack(side="left")
        ttk.Button(actions, text="Xem chương trình", command=lambda: self.expand_search(details=True)).pack(side="left", padx=6)
        self.strip_title.bind("<Configure>", lambda e: self.strip_title.configure(wraplength=max(120, e.width)))
        self.strip_facts.bind("<Configure>", lambda e: self.strip_facts.configure(wraplength=max(120, e.width)))
        perforation = tk.Canvas(self.trip_strip, autostyle=False, width=9, height=1,
                                highlightthickness=0, bg=SURFACE)
        perforation.grid(row=0, column=2, rowspan=3, sticky="ns", padx=12)
        perforation.create_line(4, 0, 4, 600, dash=(4, 5), width=2, fill=SECONDARY)
        self.strip_count = ttk.Label(self.trip_strip, text="Tạm tính", foreground=MUTED, style="Surface.TLabel")
        self.strip_count.grid(row=0, column=3, sticky="w")
        self.strip_total = ttk.Label(self.trip_strip, style="SurfaceTitle.TLabel", wraplength=204)
        self.strip_total.grid(row=1, column=3, sticky="w")
        self.strip_price_button = ttk.Button(self.trip_strip, text="Dịch vụ và giá ↓", command=self.go_to_services)
        self.strip_price_button.grid(row=2, column=3, sticky="w")
        strip_mode = [None]
        def fit_strip(event):
            narrow = event.width < 690
            if strip_mode[0] == narrow:
                return
            strip_mode[0] = narrow
            if narrow:
                self.strip_photo.grid_remove()
                perforation.grid_remove()
                for row, widget in enumerate((self.strip_title, self.strip_facts, actions)):
                    widget.grid_configure(row=row, column=0, columnspan=4, sticky="ew")
                self.strip_count.grid_configure(row=3, column=0, columnspan=2, pady=(10, 0))
                self.strip_total.grid_configure(row=4, column=0, columnspan=2)
                self.strip_price_button.grid_configure(row=4, column=2, columnspan=2, sticky="e")
                self.trip_strip.columnconfigure(0, weight=1)
                self.trip_strip.columnconfigure(1, weight=0)
            else:
                self.strip_photo.grid()
                perforation.grid()
                for row, widget in enumerate((self.strip_title, self.strip_facts, actions)):
                    widget.grid_configure(row=row, column=1, columnspan=1, sticky="ew")
                self.strip_count.grid_configure(row=0, column=3, columnspan=1, pady=0)
                self.strip_total.grid_configure(row=1, column=3, columnspan=1)
                self.strip_price_button.grid_configure(row=2, column=3, columnspan=1, sticky="w")
                self.trip_strip.columnconfigure(0, weight=0)
                self.trip_strip.columnconfigure(1, weight=1)
        self.trip_strip.bind("<Configure>", fit_strip)
        left, self.trip_detail = self.columns(self.choice_section, "Tìm chuyến phù hợp", "Chuyến đã chọn")
        self.keep_trip_button = ttk.Button(self.choice_section, text="Tiếp tục nhập khách ↓", command=self.collapse_search)
        self.keep_trip_button.pack(anchor="w", pady=(8, 0))
        self.query = field(left, "Tên tour hoặc điểm đến")
        self.query.bind("<KeyRelease>", lambda event: self.search())
        self.destination = field(left, "Điểm đến", choices=["Tất cả"] + sorted({t["destination"] for t in self.app.service.list_tours()}))
        self.destination.bind("<<ComboboxSelected>>", lambda event: self.search())
        self.trip_options = RecordList(left, self.select_trip_card, height=220,
                                       photo_for=lambda code: self.records[code])
        # Mũi tên chỉ duyệt, Enter hoặc nhấn thẻ mới chuyển sang nhập khách.
        self.trip_options.on_activate = self.collapse_search
        self.trip_options.pack(fill="both", expand=True, pady=(8, 0))
        self.trip_value = tk.StringVar(self)
        self.search()

    def go_to_services(self):
        self.go_to_section("services")

    def go_to_section(self, section):
        if self.saved or self.processing:
            return
        if self.step:
            self.show_step(0)
        if section == "contact":
            self.set_contact_expanded(True)
            anchor, target = self.people_section, self.entries["name"]
        elif section == "people":
            anchor, target = self.people_section, self.open_person_button if self.passengers else self.person_name
        else:
            anchor = self.services_section
            target = next(iter(self.selected_services.values()), self.review_shortcut)
        viewport = getattr(self.app, "viewport", None)
        if viewport is not None:
            self.update_idletasks()
            top = anchor.winfo_rooty() - self.app.content.winfo_rooty()
            viewport.yview_moveto(max(0, top - 10) / max(1, self.app.content.winfo_height()))
        target.focus_set()

    def select_trip_card(self):
        try:
            code = self.trip_options.selected()
        except ValueError:
            return
        self.trip_value.set(code)
        self.choose()

    def collapse_search(self):
        if not self.trip_value.get() or self.departure_code not in self.records:
            return
        self.search_expanded = False
        self.choice_section.pack_forget()
        self.trip_strip.pack(before=self.people_section, fill="x", pady=(0, 12))
        viewport = getattr(self.app, "viewport", None)
        if viewport is not None:
            viewport.yview_moveto(0)
        self.change_trip.focus_set()

    def expand_search(self, details=False):
        self.search_expanded = True
        self.trip_strip.pack_forget()
        self.choice_section.pack(before=self.people_section, fill="x", pady=(0, 12))
        if not details:
            self.query.focus_set()
        viewport = getattr(self.app, "viewport", None)
        if viewport is not None:
            viewport.yview_moveto(0)

    @staticmethod
    def columns(page, left_title, right_title):
        area = ttk.Frame(page)
        area.pack(fill="x")
        sections = []
        panels = []
        for i, title in enumerate((left_title, right_title)):
            area.columnconfigure(i, weight=1, uniform="booking")
            section = ttk.Frame(area, padding=16, style="Card.TFrame")
            section.grid(row=0, column=i, sticky="new", padx=(0, 8) if i == 0 else (8, 0))
            ttk.Label(section, text=title, style="SurfaceTitle.TLabel").pack(anchor="w", pady=(0, 12))
            body = ttk.Frame(section, style="Surface.TFrame")
            body.pack(fill="x")
            sections.append(body)
            panels.append(section)
        last_mode = [None]

        def reflow(event):
            compact = event.width < 800
            if last_mode[0] == compact:
                return
            last_mode[0] = compact
            for i, panel in enumerate(panels):
                panel.grid(row=i if compact else 0, column=0 if compact else i,
                           sticky="new", padx=0 if compact else ((0, 8) if i == 0 else (8, 0)),
                           pady=(0, 12) if compact else 0)
            area.columnconfigure(1, weight=0 if compact else 1,
                                 uniform="" if compact else "booking")
        area.bind("<Configure>", reflow)
        return sections

    @staticmethod
    def line(parent, text, style="Surface.TLabel", **kwargs):
        if style == "Muted.TLabel":
            kwargs.setdefault("foreground", MUTED)
            style = "Surface.TLabel"
        return wrapped_label(parent, text, style=style, **kwargs)

    def search(self):
        query = self.query.get().strip().casefold()
        active = {t["code"] for t in self.app.service.list_tours() if t["active"]}
        self.records = {
            r["code"]: r for r in self.app.service.search()
            if r["tour_code"] in active and r["status"] == "open" and r["remaining"] > 0
            and datetime.fromisoformat(r["starts_at"]) > self.app.service.now()
        }
        target = self.destination.get()
        rows = [r for r in self.records.values()
                if query in f"{r['tour_name']} {r['destination']} {r['code']}".casefold()
                and (target == "Tất cả" or target == r["destination"])]
        previous = self.departure_code
        self.trip_options.on_select = None
        self.trip_options.fill(
            (r["code"], r["tour_name"],
             f"{datetime.fromisoformat(r['starts_at']):%d/%m/%Y · %H:%M}",
             f"{money(r['price'])} · Còn {r['remaining']} chỗ")
            for r in rows
        )
        self.trip_options.on_select = self.select_trip_card
        visible = set(self.trip_options.rows)
        if previous in visible:
            self.trip_options.select(previous, focus=False)
            self.trip_value.set(previous)
        elif previous is None and rows:
            self.trip_value.set(rows[0]["code"])
        else:
            self.trip_options.select(None, focus=False)
            self.trip_value.set("")
        self.choose()

    def choose(self):
        code = self.trip_value.get()
        if hasattr(self, "save_button") and self.step == 0:
            self.save_button.configure(state="normal" if code else "disabled")
        for child in self.trip_detail.winfo_children():
            child.destroy()
        if not code:
            self.keep_trip_button.configure(state="disabled")
            self.expand_search()
            self.line(self.trip_detail, "Chọn một chuyến đang mở bán để xem thời gian và chỗ còn.", "Muted.TLabel")
            return
        self.keep_trip_button.configure(state="normal")
        if code != self.departure_code:
            self.displayed = None
            for option in self.selected_services.values():
                option.value.set(False)
        self.departure_code = code
        record = self.records[code]
        stamp = datetime.fromisoformat(record["starts_at"])
        self.strip_photo.configure(image=travel_photo(self.strip_photo, record, size=(72, 80), radius=10))
        self.strip_title.configure(text=record["tour_name"])
        self.strip_facts.configure(text=f"{record['destination']} · {stamp:%d/%m/%Y · %H:%M}\n"
                                   f"{code} · Còn {record['remaining']} chỗ · {money(record['price'])} / người lớn")
        image = ttk.Label(self.trip_detail, style="Surface.TLabel")
        image.pack(fill="x", pady=(0, 12))
        image.configure(image=travel_photo(image, record, size=(260, 135), radius=12))
        status_badge(self.trip_detail, "Đang mở bán", "success").pack(anchor="w", pady=(0, 6))
        self.line(self.trip_detail, record["tour_name"], font=("Segoe UI", 15, "bold"))
        when = datetime.fromisoformat(record["starts_at"]).strftime("%d/%m/%Y lúc %H:%M")
        self.line(self.trip_detail, f"{record['destination']} · {when}")
        tour = record.get("snapshot") or next(t for t in self.app.service.list_tours() if t["code"] == record["tour_code"])
        self.line(self.trip_detail, f"{tour['days']} ngày · Còn {record['remaining']} chỗ", "Muted.TLabel")
        self.line(self.trip_detail, money(record["price"]) + " / người lớn", font=("Segoe UI", 14, "bold"), foreground=PRIMARY)
        for day in tour["itinerary"]:
            places = " → ".join(a["place"] for a in day["activities"])
            self.line(self.trip_detail, f"Ngày {day['day']} · {places or 'Chưa có hoạt động'}", "Muted.TLabel")
        self.build_services(record.get("services", []))
        self.attempt(self.refresh_people)

    def build_people(self):
        contact, guests = self.columns(self.people_section, "Người liên hệ", "Hành khách đi tour")
        self.contact_body = contact
        self.contact_toggle = ttk.Button(contact.master, text="Thu thông tin liên hệ",
                                         command=self.toggle_contact)
        self.contact_toggle.pack(before=contact, anchor="w", pady=(0, 8))
        self.contact_summary = ttk.Label(contact.master, style="Surface.TLabel", wraplength=620)
        self.entries = {}
        self.contact_errors = {}
        saved = ttk.Frame(contact, style="Surface.TFrame")
        saved.pack(fill="x")
        saved.columnconfigure(0, weight=1, uniform="saved")
        saved.columnconfigure(1, weight=1, uniform="saved")
        saved_fields = []
        for column in range(2):
            cell = ttk.Frame(saved, style="Surface.TFrame")
            cell.grid(row=0, column=column, sticky="new", padx=(0, 8) if column == 0 else 0)
            saved_fields.append(cell)
        self.customer_query = field(saved_fields[0], "Tìm hồ sơ đã lưu")
        self.customer_query.bind("<KeyRelease>", lambda event: self.attempt(self.search_customers))
        self.customer_picker = field(saved_fields[1], "Chọn hồ sơ khách", choices=[])
        self.customer_picker.bind("<<ComboboxSelected>>", lambda event: self.attempt(lambda: self.switch_contact(True)))
        ttk.Button(contact, text="Nhập khách mới", command=lambda: self.attempt(lambda: self.switch_contact(False))).pack(anchor="w", pady=(0, 6))
        fields = ttk.Frame(contact, style="Surface.TFrame")
        fields.pack(fill="x", pady=(4, 0))
        groups = []
        for index, (key, title) in enumerate((("name", "Họ tên *"), ("phone", "Điện thoại *"), ("email", "Email *"), ("code", "Mã đơn *"))):
            group = ttk.Frame(fields, style="Surface.TFrame")
            groups.append(group)
            value = "DK-" + uuid4().hex[:8].upper() if key == "code" else ""
            self.entries[key] = field(group, title, value)
            self.contact_errors[key] = ttk.Label(group, foreground=DANGER, style="Surface.TLabel")

        def fit_contact(event):
            columns = 2 if event.width >= 400 else 1
            fields.columnconfigure(0, weight=1, uniform="contact")
            fields.columnconfigure(1, weight=1 if columns == 2 else 0, uniform="contact" if columns == 2 else "")
            for index, group in enumerate(groups):
                group.grid(row=index // columns, column=index % columns, sticky="new",
                           padx=(0, 8) if columns == 2 and index % columns == 0 else 0)
        fields.bind("<Configure>", fit_contact)
        self.contact_travels = tk.BooleanVar(self, False)
        ttk.Checkbutton(contact, text="Người liên hệ cũng đi tour", variable=self.contact_travels,
                        command=lambda: self.attempt(self.update_contact_passenger)).pack(anchor="w", pady=(8, 4))
        self.contact_birth_group = ttk.Frame(contact, style="Surface.TFrame")
        self.contact_birth = field(self.contact_birth_group, "Ngày sinh người liên hệ * (YYYY-MM-DD)")
        add_date_picker(self.contact_birth)
        self.contact_birth.bind("<<DatePicked>>", lambda event: self.attempt(self.update_contact_passenger))
        self.contact_birth.bind("<FocusOut>", lambda event: self.attempt(lambda: self.update_contact_passenger(focus_invalid=False)))
        self.entries["name"].bind("<FocusOut>", lambda event: self.attempt(lambda: self.update_contact_passenger(focus_invalid=False)))
        self.save_profile = tk.BooleanVar(self, False)
        ttk.Checkbutton(contact, text="Lưu hồ sơ để chọn nhanh cho lần đăng ký sau", variable=self.save_profile).pack(anchor="w", pady=(8, 4))
        self.saved_passenger_panel = ttk.Frame(guests, style="Surface.TFrame")
        self.saved_passenger_panel.pack(fill="x")
        self.add_saved_button = ttk.Button(guests, text="Thêm các khách đã chọn", command=lambda: self.attempt(self.add_saved_passenger))
        self.add_saved_button.pack(anchor="w", pady=(0, 8))
        self.add_saved_button.configure(state="disabled")
        self.open_person_button = ttk.Button(guests, text="+ Thêm hành khách", command=self.new_person)
        self.open_person_button.pack(anchor="w", pady=(0, 8))
        self.open_person_button.configure(state="disabled")
        self.passenger_form = ttk.Frame(guests, padding=8, style="Surface.TFrame")
        self.passenger_form.pack(fill="x")
        person_fields = ttk.Frame(self.passenger_form, style="Surface.TFrame")
        person_fields.pack(fill="x")
        person_fields.columnconfigure(0, weight=1)
        person_fields.columnconfigure(1, weight=1)
        person_name_cell = ttk.Frame(person_fields, style="Surface.TFrame")
        person_name_cell.grid(row=0, column=0, sticky="new", padx=(0, 8))
        person_birth_cell = ttk.Frame(person_fields, style="Surface.TFrame")
        person_birth_cell.grid(row=0, column=1, sticky="new")
        self.person_name = field(person_name_cell, "Họ tên hành khách *")
        self.person_birth = field(person_birth_cell, "Ngày sinh * · YYYY-MM-DD", kind="birth")
        def fit_person(event):
            narrow = event.width < max(390, person_name_cell.winfo_reqwidth() +
                                       person_birth_cell.winfo_reqwidth() + 12)
            person_name_cell.grid_configure(padx=0 if narrow else (0, 8))
            person_birth_cell.grid_configure(row=1 if narrow else 0, column=0 if narrow else 1)
            person_fields.columnconfigure(1, weight=0 if narrow else 1)
        person_fields.bind("<Configure>", fit_person)
        self.person_error = self.line(self.passenger_form, "", foreground=DANGER)
        controls = ttk.Frame(self.passenger_form, style="Surface.TFrame")
        controls.pack(fill="x")
        self.add_person_button = button(controls, "Thêm vào đơn", lambda: self.attempt(self.add_person))
        self.cancel_person_button = button(controls, "Bỏ sửa", self.cancel_person_edit)
        self.cancel_person_button.configure(state="disabled")
        self.people_subtotal = self.line(guests, "", foreground=PRIMARY, font=("Segoe UI", 11, "bold"))
        self.guest_rows = ttk.Frame(guests, style="Surface.TFrame")
        self.guest_rows.pack(fill="x")
        self.search_customers()

    def search_customers(self):
        self.customer_records = self.app.service.list_customers(self.customer_query.get().strip())
        labels = [f"{row['name']} · {row['phone']} · {row['email']} · {row['id'][:8]}" for row in self.customer_records]
        self.customer_picker.configure(values=labels)
        index = next((i for i, row in enumerate(self.customer_records) if row["id"] == self.customer_id), None)
        self.customer_picker.set(labels[index] if index is not None else "")

    def switch_contact(self, from_picker):
        """Bảo vệ phần nhập tay khi người dùng chuyển hồ sơ trong cùng bản nháp."""
        keys = ("name", "phone", "email")
        index = self.customer_picker.current() if from_picker else -1
        if from_picker and (index < 0 or self.customer_records[index]["id"] == self.customer_id):
            return
        target = tuple(self.customer_records[index][key] for key in keys) if from_picker else ("", "", "")
        current = tuple(self.entries[key].get().strip() for key in keys)
        discards_edit = current != self._loaded_contact and current != target
        if (discards_edit or self.contact_travels.get()) and not messagebox.askyesno(
                "Đổi người liên hệ", "Thay thông tin liên hệ đang soạn? "
                "Lựa chọn người liên hệ cùng đi sẽ được đặt lại.", parent=self.app.root):
            if from_picker:
                self.search_customers()  # Khôi phục lựa chọn cũ; không đụng tới nội dung nhập.
            return
        if from_picker:
            self.choose_customer()
        else:
            self.new_customer()

    def choose_customer(self):
        index = self.customer_picker.current()
        if index < 0:
            return
        record = self.customer_records[index]
        self.contact_travels.set(False)
        self.update_contact_passenger()
        if record["id"] != self.customer_id:
            for person in self.passengers:
                person.pop("profile_id", None)
        self.customer_id = record["id"]
        for key in ("name", "phone", "email"):
            self.entries[key].delete(0, "end")
            self.entries[key].insert(0, record[key])
        self._loaded_contact = tuple(record[key] for key in ("name", "phone", "email"))
        self.saved_passengers = record["passengers"]
        for child in self.saved_passenger_panel.winfo_children():
            child.destroy()
        self.saved_passenger_choices = {}
        for person in self.saved_passengers:
            choice = field(self.saved_passenger_panel, f"{person['name']} · {person['birth_date']}", False, "check")
            self.saved_passenger_choices[person["id"]] = choice
        self.add_saved_button.configure(state="normal" if self.saved_passengers else "disabled")
        self.contact_birth_group.pack_forget()
        self.contact_birth.delete(0, "end")
        self.set_contact_expanded(True)
        self.displayed = None
        self.refresh_people()

    def new_customer(self):
        self.contact_travels.set(False)
        self.update_contact_passenger()
        self.customer_id = None
        self.customer_picker.set("")
        self.saved_passengers = []
        for child in self.saved_passenger_panel.winfo_children():
            child.destroy()
        self.saved_passenger_choices = {}
        self.add_saved_button.configure(state="disabled")
        self.contact_birth_group.pack_forget()
        self.contact_birth.delete(0, "end")
        for key in ("name", "phone", "email"):
            self.entries[key].delete(0, "end")
        self._loaded_contact = ("", "", "")
        for person in self.passengers:
            person.pop("profile_id", None)
        self.set_contact_expanded(True)
        self.entries["name"].focus_set()
        self.displayed = None
        self.refresh_people()

    def add_saved_passenger(self):
        selected = [person for person in self.saved_passengers if self.saved_passenger_choices[person["id"]].get()]
        if not selected:
            raise ValueError("Chọn ít nhất một hành khách đã lưu để thêm vào đơn.")
        existing = {person.get("profile_id") for person in self.passengers}
        if any(person["id"] in existing for person in selected):
            raise ValueError("Hành khách đã có trong bản nháp.")
        candidate = self.passengers + [dict(name=p["name"], birth_date=p["birth_date"], profile_id=p["id"]) for p in selected]
        self.app.service.quote(self.departure_code, candidate, [])
        self.passengers[:] = candidate
        for choice in self.saved_passenger_choices.values():
            choice.value.set(False)
        self.refresh_people()
        self.displayed = None

    def update_contact_passenger(self, *, focus_invalid=True):
        if not self.contact_travels.get():
            self.contact_birth_group.pack_forget()
            if self.contact_passenger_index is not None and self.contact_added_passenger:
                self.remove_person(self.contact_passenger_index)
            self.contact_passenger_index = None
            self.contact_added_passenger = False
            return
        self.contact_birth_group.pack(fill="x")
        name = self.entries["name"].get().strip()
        if not name:
            raise ValueError("Nhập tên người liên hệ trước khi thêm vào danh sách đi tour.")
        try:
            birth = date.fromisoformat(self.contact_birth.get().strip()).isoformat()
        except ValueError:
            self.set_contact_expanded(True)
            if focus_invalid:
                self.contact_birth.focus_set()
            raise ValueError("Chọn ngày sinh trên lịch hoặc nhập theo dạng YYYY-MM-DD, ví dụ 1990-03-25.") from None
        candidate = deepcopy(self.passengers)
        index = self.contact_passenger_index
        added = self.contact_added_passenger
        matching = next((i for i, person in enumerate(candidate)
                         if person["name"].strip().casefold() == name.casefold()
                         and person["birth_date"] == birth), None)
        removed_index = None
        if matching is not None:
            if added and index != matching:
                removed_index = index
                candidate.pop(index)
                matching -= int(index < matching)
                added = False
            index = matching
        elif index is None or not added:
            # An existing manually added passenger keeps their identity when the contact changes.
            candidate.append(dict(name=name, birth_date=birth))
            index = len(candidate) - 1
            added = True
        if added:
            candidate[index].update(name=name, birth_date=birth)
        self.app.service.quote(self.departure_code, candidate, [])
        self.passengers[:] = candidate
        self.contact_passenger_index = index
        self.contact_added_passenger = added
        if removed_index is not None:
            if self.editing_index == removed_index:
                self.cancel_person_edit()
            elif self.editing_index is not None and self.editing_index > removed_index:
                self.editing_index -= 1
        self.refresh_people()
        self.displayed = None

    def set_representative(self, index, selected):
        candidate = deepcopy(self.passengers)
        for position, person in enumerate(candidate):
            person.pop("representative", None)
            if selected and position == index:
                person["representative"] = True
        quoted = self.app.service.quote(self.departure_code, candidate, [])
        self.passengers[:] = candidate
        self.refresh_people(quoted)
        self.displayed = None

    def toggle_contact(self):
        self.set_contact_expanded(not bool(self.contact_body.winfo_manager()))

    def set_contact_expanded(self, expanded):
        if expanded:
            self.contact_summary.pack_forget()
            self.contact_body.pack(fill="x")
            self.contact_toggle.configure(text="Thu thông tin liên hệ")
        else:
            self.contact_body.pack_forget()
            name = self.entries["name"].get().strip()
            phone = self.entries["phone"].get().strip()
            email = self.entries["email"].get().strip()
            self.contact_summary.configure(text=f"{name} · {phone}\n{email}")
            self.contact_summary.pack(fill="x")
            self.contact_toggle.configure(text="Chỉnh thông tin liên hệ")

    def new_person(self):
        self.editing_index = None
        self.person_name.delete(0, "end")
        self.person_birth.delete(0, "end")
        self.passenger_form.pack(before=self.guest_rows, fill="x")
        self.open_person_button.configure(state="disabled")
        self.cancel_person_button.configure(state="normal" if self.passengers else "disabled")
        self.add_person_button.configure(text="Thêm vào đơn")
        self.person_name.focus_set()

    def edit_person(self, index):
        if self.editing_index == index:
            self.person_name.focus_set()
            return
        draft_name = self.person_name.get().strip()
        changed = bool(draft_name)
        if self.editing_index is not None:
            previous = self.passengers[self.editing_index]
            changed = draft_name != previous["name"] or self.person_birth.get() != previous["birth_date"]
        if changed and not messagebox.askyesno("Đang nhập hành khách", "Bỏ phần nhập chưa lưu để sửa hành khách khác?", parent=self.app.root):
            return
        self.editing_index = index
        self.passenger_form.pack(before=self.guest_rows, fill="x")
        self.open_person_button.configure(state="disabled")
        person = self.passengers[index]
        self.person_name.delete(0, "end")
        self.person_name.insert(0, person["name"])
        self.person_birth.set_date(person["birth_date"])
        self.add_person_button.configure(text="Lưu hành khách")
        self.cancel_person_button.configure(state="normal")
        self.person_error.configure(text="")
        self.person_name.focus_set()

    def cancel_person_edit(self):
        self.editing_index = None
        self.person_name.delete(0, "end")
        self.person_birth.delete(0, "end")
        self.add_person_button.configure(text="Thêm vào đơn")
        self.cancel_person_button.configure(state="disabled")
        self.person_error.configure(text="")
        if self.passengers:
            self.passenger_form.pack_forget()
            self.open_person_button.configure(state="normal")

    def add_person(self):
        name = self.person_name.get().strip()
        try:
            if not name:
                self.person_name.focus_set()
                raise ValueError("Nhập họ tên hành khách.")
            try:
                birth = self.person_birth.get_date()
            except ValueError:
                self.person_birth.focus_set()
                raise ValueError("Nhập hoặc chọn ngày sinh hành khách theo năm-tháng-ngày.") from None
            if birth > self.app.service.now().date():
                raise ValueError("Ngày sinh cần từ hôm nay trở về trước.")
            candidate = deepcopy(self.passengers)
            person = {} if self.editing_index is None else deepcopy(candidate[self.editing_index])
            person.update(name=name, birth_date=birth.isoformat())
            if self.editing_index is None:
                candidate.append(person)
            else:
                candidate[self.editing_index] = person
            self.app.service.quote(self.departure_code, candidate, [])
        except (ValueError, KeyError, TypeError) as exc:
            self.person_error.configure(text=error_text(exc))
            raise
        self.passengers[:] = candidate
        if self.editing_index is not None and self.editing_index == self.contact_passenger_index:
            self.entries["name"].delete(0, "end")
            self.entries["name"].insert(0, name)
            self.contact_birth.delete(0, "end")
            self.contact_birth.insert(0, birth.isoformat())
        self.cancel_person_edit()
        self.refresh_people()
        if self.winfo_width() < 800 and all(self.entries[k].get().strip() for k in ("name", "phone", "email")):
            self.set_contact_expanded(False)
        self.displayed = None

    def refresh_people(self, quoted=None):
        if quoted is None:
            quoted = self.app.service.quote(self.departure_code, self.passengers, []) if self.passengers else {"passengers": [], "ticket_total": 0}
        for child in self.guest_rows.winfo_children():
            child.destroy()
        for index, person in enumerate(quoted["passengers"]):
            card = ttk.Frame(self.guest_rows, padding=(0, 10), style="Surface.TFrame")
            card.pack(fill="x")
            card.columnconfigure(0, weight=1)
            identity = ttk.Frame(card, style="Surface.TFrame")
            identity.grid(row=0, column=0, sticky="new")
            self.line(identity, f"{index + 1:02d}   {person['name']}", font=("Segoe UI", 11, "bold"))
            self.line(identity, f"{person['birth_date']} · {passenger_age_label(person['age'])}", "Muted.TLabel")
            price = ttk.Label(card, text=money(person["price"]), foreground=PRIMARY,
                              font=("Segoe UI", 11, "bold"), style="Surface.TLabel")
            price.grid(row=0, column=1, sticky="ne", padx=(8, 0))
            if person["age"] >= MIN_REPRESENTATIVE_AGE:
                representative = tk.BooleanVar(card, person.get("representative", False))
                ttk.Checkbutton(card, text="Đại diện đoàn", variable=representative,
                                command=lambda i=index, value=representative: self.set_representative(i, value.get())).grid(row=1, column=0, sticky="w")
            actions = ttk.Frame(card, style="Surface.TFrame")
            actions.grid(row=2, column=0, columnspan=2, sticky="ew")
            button(actions, "Sửa", lambda i=index: self.edit_person(i))
            button(actions, "Xóa", lambda i=index: self.attempt(lambda: self.remove_person(i)))
            ttk.Separator(self.guest_rows).pack(fill="x")
        available = next((d["remaining"] for d in self.app.service.search() if d["code"] == self.departure_code), 0)
        self.people_subtotal.configure(text=f"{len(self.passengers)} khách · {money(quoted['ticket_total'])}\nChuyến còn {available} chỗ")
        self.attempt(self.update_service_total)

    def remove_person(self, index):
        self.passengers.pop(index)
        if self.contact_passenger_index == index:
            self.contact_passenger_index = None
            self.contact_added_passenger = False
            self.contact_travels.set(False)
            self.contact_birth_group.pack_forget()
        elif self.contact_passenger_index is not None and self.contact_passenger_index > index:
            self.contact_passenger_index -= 1
        if self.editing_index == index:
            self.cancel_person_edit()
        elif self.editing_index is not None and self.editing_index > index:
            self.editing_index -= 1
        self.refresh_people()
        self.displayed = None

    def build_services(self, services):
        chosen = {code: w.get() for code, w in self.selected_services.items()}
        for child in self.services_section.winfo_children():
            child.destroy()
        options, totals = self.columns(self.services_section, "Dịch vụ của chuyến", "Giá tạm tính")
        self.selected_services = {}
        for item in services:
            code = item["code"]
            option = field(options, item["name"], chosen.get(code, False), "check")
            self.selected_services[code] = option
            option.configure(command=lambda: self.attempt(self.update_service_total))
            self.line(options, money(item["price"]) + (" / người" if item["unit"] == "person" else " / đơn"), "Muted.TLabel")
            ttk.Separator(options).pack(fill="x", pady=3)
        if not services:
            self.line(options, "Chuyến này chỉ áp dụng giá vé. Bạn có thể tiếp tục xem lại đơn.")
        self.service_lines = ttk.Frame(totals, style="Surface.TFrame")
        self.service_lines.pack(fill="x")
        self.service_total = self.line(totals, "", font=("Segoe UI", 15, "bold"), foreground=PRIMARY)
        self.review_shortcut = ttk.Button(totals, text="Kiểm tra đơn", style="Primary.TButton",
                                          command=lambda: self.save_button.invoke())
        self.review_shortcut.pack(anchor="w", pady=(8, 0))
        self.attempt(self.update_service_total)

    def update_service_total(self):
        self.flow_total.configure(text="Tạm tính cần kiểm tra")
        if hasattr(self, "strip_total"):
            self.strip_count.configure(text=f"Tạm tính · {len(self.passengers)} khách")
            self.strip_total.configure(text="Cần kiểm tra")
        quoted = self.quote() if self.passengers else {"ticket_total": 0, "services": [], "services_total": 0, "total": 0}
        self.flow_total.configure(text=f"{len(self.passengers)} khách · {money(quoted['total'])}")
        self.fit_section_links()
        if hasattr(self, "strip_total"):
            self.strip_total.configure(text=money(quoted["total"]))
        for child in self.service_lines.winfo_children():
            child.destroy()
        self.line(self.service_lines, f"Vé · {len(self.passengers)} khách   {money(quoted['ticket_total'])}")
        for item in quoted["services"]:
            self.line(self.service_lines, f"{item['name']} × {item['quantity']}   {money(item['total'])}")
        self.line(self.service_lines, f"Dịch vụ   {money(quoted['services_total'])}", "Muted.TLabel")
        ttk.Separator(self.service_lines).pack(fill="x", pady=5)
        self.service_total.configure(text="Tổng dự kiến\n"+money(quoted["total"]))

    def build_review(self):
        details, bill = self.columns(self.pages[1], "Kiểm tra thông tin chuyến", "Tổng giá trị đăng ký")
        self.review = self.line(details, "", font=("Segoe UI", 13, "bold"))
        self.review_program_button = ttk.Button(details, text="Xem lịch trình đang xác nhận",
                                                command=self.toggle_review_program)
        self.review_program_button.pack(anchor="w", pady=(2, 6))
        self.review_program = self.line(details, "", "Muted.TLabel")
        self.review_program.pack_forget()
        self.review_contact = self.line(details, "")
        self.review_people = ttk.Frame(details, style="Surface.TFrame")
        self.review_people.pack(fill="x")
        self.edit_people_button = ttk.Button(details, text="Chỉnh sửa thông tin", command=self.edit_people)
        self.edit_people_button.pack(anchor="w", pady=8)
        self.total = self.line(bill, "", font=("Segoe UI", 22, "bold"), foreground=PRIMARY)
        self.receipt = ttk.Frame(bill, style="Surface.TFrame")
        self.receipt.pack(fill="x")
        self.review_badge = status_badge(bill, "Chờ bạn xác nhận", "info")
        self.review_badge.pack(anchor="w", pady=8)
        self.confirmation_note = self.line(bill, "Xác nhận sẽ tạo đơn và giữ chỗ. Giá trị dự kiến được theo dõi riêng với thanh toán.", "Muted.TLabel")

    def edit_people(self):
        if self.saved:
            return
        self.error.configure(text="")
        self.show_step(0)
        self.set_contact_expanded(True)
        self.entries["name"].focus_set()

    def quote(self):
        return self.app.service.quote(self.departure_code,self.passengers,[c for c,w in self.selected_services.items() if w.get()])

    def toggle_review_program(self):
        if self.review_program.winfo_manager():
            self.review_program.pack_forget()
            self.review_program_button.configure(text="Xem lịch trình đang xác nhận")
        else:
            self.review_program.pack(fill="x", after=self.review_program_button, pady=(0, 8))
            self.review_program_button.configure(text="Thu lịch trình")

    def render_quote(self, quote):
        self.flow_total.configure(text=f"{len(quote['passengers'])} khách · {money(quote['total'])}")
        self.fit_section_links()
        trip = quote["trip"]
        when = datetime.fromisoformat(quote["starts_at"]).strftime("%d/%m/%Y lúc %H:%M")
        self.review.configure(text=f"{trip['name']}\n{trip['destination']} · {trip['days']} ngày\n"
                                   f"{when} · {trip['departure_code']}")
        lines = []
        for day in trip["itinerary"]:
            lines.append(f"Ngày {day['day']}")
            for item in day["activities"]:
                lines.append(f"{item['start']}–{item['end']} · {item['place']} · {item['description']}")
            if not day["activities"]:
                lines.append("Chưa có hoạt động")
        self.review_program.configure(text="\n".join(lines) or "Chưa có lịch trình.")
        self.review_contact.configure(text="\n".join(self.entries[k].get() for k in ("name", "phone", "email")))
        self.total.configure(text=money(quote["total"]))
        for panel in (self.receipt, self.review_people):
            for child in panel.winfo_children():
                child.destroy()
        self.line(self.review_people, f"Hành khách · {len(quote['passengers'])} chỗ", font=("Segoe UI", 11, "bold"))
        for person in quote["passengers"]:
            label = f"{person['name']} · {passenger_age_label(person['age'])}"
            if person.get("representative"):
                label += " · Đại diện đoàn"
            self.line(self.review_people, label)
        if quote["services"]:
            self.line(self.review_people, "Dịch vụ đã chọn", font=("Segoe UI", 11, "bold"))
            for item in quote["services"]:
                self.line(self.review_people, f"{item['name']} × {item['quantity']}")
        self.line(self.receipt, "Tiền vé    " + money(quote["ticket_total"]), font=("Segoe UI", 11, "bold"))
        for person in quote["passengers"]:
            self.line(self.receipt, f"{person['name']}   {money(person['price'])}", "Muted.TLabel")
        ttk.Separator(self.receipt).pack(fill="x", pady=8)
        self.line(self.receipt, "Dịch vụ    " + money(quote["services_total"]), font=("Segoe UI", 11, "bold"))
        for item in quote["services"]:
            self.line(self.receipt, f"{item['name']} × {item['quantity']}   {money(item['total'])}", "Muted.TLabel")

    def contact_error(self, key, text):
        self.set_contact_expanded(True)
        message = self.contact_errors[key]
        message.configure(text=text)
        message.pack(anchor="w")
        self.entries[key].focus_set()
        raise ValueError(text)

    def validate_people(self):
        for message in self.contact_errors.values():
            message.pack_forget()
        for key, label in (("code", "Mã đơn"), ("name", "Người liên hệ")):
            if not self.entries[key].get().strip():
                self.contact_error(key, f"Điền {label.lower()} trước khi tiếp tục.")
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",self.entries["email"].get().strip()):
            self.contact_error("email", "Kiểm tra email liên hệ.")
        if not re.fullmatch(r"(?:0[35789]\d{8}|\+84[35789]\d{8})",self.entries["phone"].get().strip()):
            self.contact_error("phone", "Kiểm tra số điện thoại liên hệ.")
        if not self.passengers:
            self.person_name.focus_set()
            raise ValueError("Thêm ít nhất một hành khách.")
        self.quote()

    def show_step(self, step):
        self.step = step
        if step == 0:
            complete = all(self.entries[k].get().strip() for k in ("name", "phone", "email"))
            self.set_contact_expanded(not complete)
        for page in self.pages:
            page.pack_forget()
        self.pages[step].pack(fill="both",expand=True)
        for index, marker in enumerate(self.step_labels):
            marker.configure(style="Primary.TButton" if index == step else "TButton",
                             state="normal" if index <= step and not self.saved else "disabled")
        viewport = getattr(self.app, "viewport", None)
        if viewport is not None:
            viewport.yview_moveto(0)
        self.back_button.configure(state="disabled" if step==0 else "normal")
        self.save_button.configure(
            text="Xác nhận đăng ký" if step == 1 else "Xem lại đăng ký",
            state="disabled" if step == 0 and not self.trip_value.get() else "normal",
        )
        getattr(self.app, "update_search_control", lambda: None)()

    def return_to_step(self, step):
        if not self.saved and not self.processing and step < self.step:
            self.error.configure(text="")
            self.show_step(step)

    def back(self):
        if self.step and not self.saved:
            self.error.configure(text="")
            self.show_step(self.step-1)

    def next(self):
        if self.saved or self.processing:
            return
        def proceed():
            if self.step==0:
                if not self.trip_value.get() or self.departure_code not in self.records:
                    raise ValueError("Chọn một chuyến đang mở bán.")
                dep = next((r for r in self.app.service.search() if r["code"] == self.departure_code), None)
                if not dep or dep["status"] != "open" or dep["remaining"] < 1 or datetime.fromisoformat(dep["starts_at"]) <= self.app.service.now():
                    raise ValueError("Chuyến vừa thay đổi. Hãy chọn chuyến còn chỗ và mở bán.")
                self.update_contact_passenger()
                if self.person_name.get().strip() or self.person_birth.get().strip() or self.editing_index is not None:
                    self.add_person()
                self.validate_people()
                self.update_service_total()
                self.displayed = deepcopy(self.quote())
                self.render_quote(self.displayed)
                self.show_step(1)
            else:
                self.validate_people()
                current = self.quote()
                if current != self.displayed:
                    program_changed = self.displayed is not None and current["trip"] != self.displayed["trip"]
                    self.displayed = deepcopy(current)
                    self.render_quote(current)
                    if program_changed and not self.review_program.winfo_manager():
                        self.toggle_review_program()
                    raise ValueError("Chương trình, giá hoặc lịch vừa cập nhật. Xem lại chuyến và tổng đơn trước khi xác nhận.")
                self.save_booking()
        self.attempt(proceed)



    def save_booking(self):
        self.processing = True
        self.save_button.configure(state="disabled", text="Đang đăng ký…")
        self.back_button.configure(state="disabled")
        self.update_idletasks()
        try:
            code = self.entries["code"].get().strip()
            self.app.service.book(
                code, self.departure_code,
                {key: self.entries[key].get().strip() for key in ("name", "email", "phone")},
                self.passengers,
                [key for key, widget in self.selected_services.items() if widget.get()],
                expected_quote=self.displayed,
                customer_id=self.customer_id,
                save_profile=self.save_profile.get(),
            )
            self.saved = True
            for link in self.section_links:
                link.configure(state="disabled")
            self.review_badge.configure(text="Đã đăng ký", style="Success.Badge.TLabel")
            self.confirmation_note.configure(text="Đơn đã được lưu và giữ chỗ. Bạn có thể mở đơn để kiểm tra hoặc điều chỉnh.")
            getattr(self.app, "update_search_control", lambda: None)()
            self.edit_people_button.configure(state="disabled")
            for marker in self.step_labels:
                marker.configure(state="disabled")
            self.error.configure(foreground=PRIMARY, text=f"Đã lưu đơn {code}.")
            if hasattr(self.app, "toast"):
                self.app.toast(f"Đăng ký thành công · {code}")
            ttk.Button(self.pages[1], text="Xem đơn vừa đăng ký",
                       style="Primary.TButton", command=self.open_saved_order).pack(anchor="w", pady=12)
        finally:
            self.processing = False
            self.save_button.configure(state="disabled" if self.saved else "normal",
                                       text="Đã đăng ký" if self.saved else "Xác nhận đăng ký")
            self.back_button.configure(state="disabled" if self.saved else "normal")
