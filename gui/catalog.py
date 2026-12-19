"""Quản lý tour và lịch trình chuẩn."""

from copy import deepcopy
import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
from gui.widgets import BLUE, Dialog, DataTable, INK, MUTED, QUARTER_HOURS, button, departure_summary, field, list_editor, money
from gui.record_list import RecordList
from gui.travel_images import travel_photo, image_key, photo_credits
from gui.design import (PRIMARY, SECONDARY, BACKGROUND, SURFACE, BORDER, SELECTED,
                        WARNING, DANGER, DISPLAY_FONT, PALE, search_bar, status_badge)
from datetime import datetime, time
from models.lich_trinh import LichTrinh
from models.hoat_dong_lich_trinh import HoatDongLichTrinh
from models.pricing import adult_fare
from gui.discovery import random_dialog, recommendation_dialog
from gui.program_export import export_program
from gui.catalog_import import CatalogImportDialog
from gui.destination_api import OnlineDestinationDialog
from gui.fare_cards import FareCards


class InlineEditor(ttk.Frame):
    """A contextual editing panel with a visible save result."""
    def __init__(self, owner, title):
        super().__init__(owner)
        self.owner = owner
        owner.editor = self
        owner.list_header.pack_forget()
        owner.panel_button.pack_forget()
        owner.workspace.pack_forget()
        self.pack(fill="both", expand=True)
        ttk.Label(self, text=title, font=("Segoe UI", 17, "bold")).pack(anchor="w", pady=(0, 10))
        self.actions = ttk.Frame(self)
        self.actions.pack(side="bottom", fill="x", pady=10)
        self.error = ttk.Label(self, foreground=DANGER, wraplength=520)
        self.error.pack(side="bottom", fill="x")
        self.save_button = button(self.actions, "Lưu thay đổi", lambda: None, True)
        button(self.actions, "Hủy chỉnh sửa", self.cancel)
        self.body = ttk.Frame(self)
        self.body.pack(fill="both", expand=True)

    def cancel(self):
        if self.owner.can_leave():
            self.destroy()
            self.owner.refresh()

    def commit(self, action):
        def run():
            try:
                action()
                self.destroy()
                self.owner.refresh(preferred=self.saved_code)
                self.owner.open_tour_panel()
            except (ValueError, KeyError, TypeError, OSError) as exc:
                self.error.configure(text=str(exc))
        self.save_button.configure(command=run)

    def destroy(self):
        self.owner.editor = None
        super().destroy()
        if self.owner.workspace.winfo_exists():
            self.owner.workspace.pack(fill="both", expand=True)
            self.owner.list_header.pack(before=self.owner.workspace, fill="x")
            self.owner.arrange_panels()


class TourView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app, self.editor = app, None
        self.selected_code = None
        self._section_label = "Tổng quan"
        self.list_header = ttk.Frame(self)
        self.list_header.pack(fill="x")
        title = ttk.Frame(self.list_header)
        title.pack(fill="x", pady=(0, 8))
        heading = ttk.Label(title, text="Danh sách Tour", style="Title.TLabel")
        heading.pack(side="left")
        tools = ttk.Frame(title)
        tools.pack(side="right")
        if app.session.role == "Admin":
            ttk.Button(tools, text="+ Tạo Tour", style="Primary.TButton",
                       command=lambda: self.edit(False)).pack(side="right")
            self.import_button = ttk.Button(tools, text="Nhập CSV / Excel", command=lambda: app.guard(lambda: CatalogImportDialog(self)))
            self.import_button.pack(side="right", padx=4)
        ttk.Button(tools, text="Điểm đến", command=lambda: app.guard(self.destinations)).pack(side="right", padx=6)
        explore = ttk.Menubutton(tools, text="Gợi ý cho tôi")
        self.explore_menu = tk.Menu(explore, tearoff=False)
        for label, kind in (("Chuyến còn chỗ", "departure"), ("Điểm đến tham khảo", "destination")):
            self.explore_menu.add_command(label=label, command=lambda k=kind: app.guard(lambda: random_dialog(self, k)))
        explore.configure(menu=self.explore_menu)
        self.explore_menu.add_command(label="Gợi ý theo nhu cầu", command=lambda: app.guard(lambda: recommendation_dialog(self)))
        explore.pack(side="right")

        def fit_actions(event):
            stack = event.width < heading.winfo_reqwidth() + tools.winfo_reqwidth() + 12
            heading.pack_configure(side="top" if stack else "left", anchor="w")
            tools.pack_configure(side="top" if stack else "right", anchor="w", pady=(6 if stack else 0, 0))

        title.bind("<Configure>", fit_actions)
        self.catalog_count = ttk.Label(self.list_header, style="Muted.TLabel")
        self.catalog_count.pack(anchor="w", pady=(0, 18))
        self.workspace = ttk.Frame(self)
        self.workspace.pack(fill="both", expand=True)
        self.workspace.columnconfigure(0, weight=3, minsize=250)
        self.workspace.columnconfigure(1, weight=6, minsize=380)
        self.workspace.rowconfigure(1, weight=1)
        self.compact = False
        self.detail_open = False
        self.panel_button = ttk.Button(self, text="Xem hồ sơ tour", command=self.toggle_panel)
        self.filters = filters = ttk.Frame(self.workspace)
        filters.grid(row=0, column=0, sticky="ew", padx=(0, 18), pady=(0, 10))
        self._setting_query = False
        self.query = search_bar(filters, "Tìm tour hoặc điểm đến", self._query_changed)
        self.status = field(filters, "Trạng thái", choices=["Tất cả", "Hoạt động", "Ngừng"])
        self.status.bind("<<ComboboxSelected>>", lambda event: self.refresh())
        self.tour_list = RecordList(self.workspace, on_select=self.selected_tour, height=440,
                                    photo_for=lambda code: self.records[code])
        self.tour_list.grid(row=1, column=0, sticky="new", padx=(0, 18))
        # Kept as the selection source for editing commands.
        self.tour_list.on_activate = self.open_tour_panel
        self.table = self.tour_list
        self.detail = ttk.Frame(self.workspace, style="Card.TFrame", padding=16)
        self.detail.grid(row=0, column=1, rowspan=2, sticky="nsew")
        self.detail.bind("<Configure>", self.wrap_detail)
        self.bind("<Configure>", self.fit_list, add="+")
        self.tour_list.bind("<Configure>", self.fit_list, add="+")
        self.refresh()
        self.bind("<Configure>", self.responsive, add="+")

    def destinations(self):
        dialog = Dialog(self.app, "Danh mục điểm đến", 780)
        query = dialog.query = field(dialog.body, "Tìm theo mã, tên hoặc tỉnh thành")
        table = dialog.table = DataTable(dialog.body, [("code", "Mã"), ("name", "Điểm đến"),
                                                      ("province", "Tỉnh thành"), ("description", "Mô tả")], 6)
        table.pack(fill="x")
        records = {}

        def refresh(event=None):
            records.clear()
            records.update({p["code"]: p for p in self.app.service.list_destinations(query.get())})
            table.fill([(key, tuple(row[k] for k in ("code", "name", "province", "description")))
                        for key, row in records.items()])

        def edit(existing):
            row = records[table.selected()] if existing else {}
            form = Dialog(self.app, "Sửa điểm đến" if existing else "Thêm điểm đến")
            form.entries = {key: field(form.body, label, row.get(key, "")) for key, label in (
                ("code", "Mã *"), ("name", "Tên điểm đến *"), ("province", "Tỉnh thành *"), ("description", "Mô tả"))}
            if existing:
                form.entries["code"].configure(state="disabled")

            def save():
                self.app.service.save_destination(**{k: w.get() for k, w in form.entries.items()}, existing=existing)
                form.destroy()
                refresh()
                self.refresh()

            form.commit(save, False)
            form.watch_changes(*form.entries.values())
            return form

        def delete():
            code = table.selected()
            if messagebox.askyesno("Xóa điểm đến", f"Xóa {records[code]['name']}?", parent=dialog):
                self.app.service.delete_destination(code)
                refresh()

        query.bind("<KeyRelease>", lambda event: self.app.guard(refresh))
        if self.app.session.role == "Admin":
            dialog.edit = edit
            dialog.save_button.configure(text="Thêm điểm đến", command=lambda: edit(False))
            def after_online_import():
                query.delete(0, "end")
                refresh()
                self.refresh()

            button(dialog.actions, "Tra cứu điểm đến (API)", lambda: OnlineDestinationDialog(self, after_online_import))
            button(dialog.actions, "Sửa", lambda: self.app.guard(lambda: edit(True)))
            button(dialog.actions, "Xóa", lambda: self.app.guard(delete))
        else:
            dialog.save_button.configure(text="Tìm kiếm", command=lambda: self.app.guard(refresh))
        refresh()
        query.focus_set()
        return dialog

    def responsive(self, event=None):
        compact = self.winfo_width() < 850
        if compact == self.compact:
            return
        self.compact = compact
        self.arrange_panels()

    def toggle_panel(self):
        self.detail_open = not self.detail_open
        self.arrange_panels()
        viewport = getattr(self.app, "viewport", None)
        if viewport is not None:
            viewport.yview_moveto(0)

    def arrange_panels(self):
        if self.editor is not None or not self.workspace.winfo_manager():
            self.panel_button.pack_forget()
            return
        if self.compact:
            self.panel_button.pack(before=self.workspace, anchor="w", pady=(0, 8))
            self.panel_button.configure(text="‹ Danh sách tour" if self.detail_open else "Xem hồ sơ tour")
            self.workspace.columnconfigure(0, weight=1, minsize=0)
            self.workspace.columnconfigure(1, weight=0, minsize=0)
            if self.detail_open:
                self.filters.grid_remove()
                self.tour_list.grid_remove()
                self.detail.grid(row=0, column=0, rowspan=2, sticky="nsew", padx=0)
            else:
                self.detail.grid_remove()
                self.filters.grid(row=0, column=0, sticky="ew", padx=0, pady=(0, 10))
                self.tour_list.grid(row=1, column=0, sticky="new", padx=0)
        else:
            self.panel_button.pack_forget()
            self.workspace.columnconfigure(0, weight=3, minsize=300)
            self.workspace.columnconfigure(1, weight=6, minsize=380)
            self.filters.grid(row=0, column=0, sticky="ew", padx=(0, 16), pady=(0, 10))
            self.tour_list.grid(row=1, column=0, sticky="new", padx=(0, 16))
            self.detail.grid(row=0, column=1, rowspan=2, sticky="nsew", padx=0)

    def can_leave(self):
        return self.editor is None or messagebox.askyesno(
            "Đang chỉnh sửa", "Bỏ các thay đổi chưa lưu để tiếp tục?", parent=self.app.root)

    def navigation_state(self):
        self.remember_section()
        return dict(query=self.query.get(), status=self.status.get(),
                    code=self.selected_code, section=self._section_label,
                    detail_open=self.detail_open)

    def restore_navigation(self, state):
        self.status.set(state.get("status", "Tất cả"))
        self._set_query(state.get("query", ""))
        self.refresh(preferred=state.get("code"))
        if self.tour_list.rows:
            for tab in self.sections.tabs():
                if self.sections.tab(tab, "text") == state.get("section"):
                    self.sections.select(tab)
                    self.remember_section()
                    break
        self.detail_open = bool(state.get("detail_open")) and bool(self.tour_list.rows)
        self.arrange_panels()

    def remember_section(self, event=None):
        sections = getattr(self, "sections", None)
        if sections is not None and sections.winfo_exists() and sections.select():
            self._section_label = sections.tab(sections.select(), "text")

    def _query_changed(self):
        if not self._setting_query:
            self.refresh()

    def _set_query(self, value):
        # Tk fires the search trace synchronously, before selection is restored.
        self._setting_query = True
        try:
            self.query.search_variable.set(value)
        finally:
            self._setting_query = False

    def refresh(self, *, preferred=None):
        if self.editor is not None:
            return
        if not hasattr(self, "tour_list"):
            return
        query = self.query.get().strip().casefold()
        self.records = {r["code"]: r for r in self.app.service.list_tours()}
        if preferred in self.records:
            record = self.records[preferred]
            status = "Hoạt động" if record["active"] else "Ngừng"
            if (query not in (record["name"] + record["destination"] + preferred).casefold()
                    or self.status.get() not in ("Tất cả", status)):
                self.status.set("Tất cả")
                self._set_query("")
                query = ""
        active = sum(bool(row["active"]) for row in self.records.values())
        self.catalog_count.configure(text=f"{len(self.records)} tour trong danh mục  ·  {active} đang kinh doanh")
        rows = []
        for r in self.records.values():
            state = "Hoạt động" if r["active"] else "Ngừng"
            if query not in (r["name"] + r["destination"] + r["code"]).casefold():
                continue
            if self.status.get() not in ("Tất cả", state):
                continue
            rows.append((r["code"], r["name"], f"{r['destination']} · {r['days']} ngày",
                         f"{self.price_text(r)} · {state}"))
        self.tour_list.fill(rows, preferred=preferred)
        if not rows:
            self.show_detail()

    def select_tour(self, code):
        if code in self.records and code not in self.tour_list.rows:
            self.refresh(preferred=code)
        self.tour_list.select(code, focus=False, align_top=True)
        self.fit_list()
        if self.compact:
            self.detail_open = True
            self.arrange_panels()

    def fit_list(self, event=None):
        viewport = getattr(self.app, "viewport", None)
        if viewport is None:
            return
        if viewport.winfo_height() <= 1 or self.tour_list.canvas.winfo_height() <= 1:
            return
        available = viewport.winfo_rooty() + viewport.winfo_height() - self.tour_list.canvas.winfo_rooty() - 30
        height = max(140, min(460, available))
        if abs(int(self.tour_list.canvas.cget("height")) - height) > 2:
            self.tour_list.canvas.configure(height=height)

    def route(self, name, code):
        page = self.app.show(name)
        if page is not None and hasattr(page, "select_tour"):
            page.select_tour(code)

    def wrap_detail(self, event):
        def resize(parent):
            for child in parent.winfo_children():
                if isinstance(child, ttk.Label):
                    child.configure(wraplength=max(120, parent.winfo_width() - 8))
                elif isinstance(child, ttk.Frame):
                    resize(child)
        resize(self.detail)

    def create_departure(self, code):
        page = self.app.show("Đợt khởi hành")
        if page is not None:
            page.create(tour_code=code)

    @staticmethod
    def price_text(record):
        try:
            return money(adult_fare(record["price_bands"]))
        except ValueError:
            return "Chưa có giá"

    def selected_tour(self):
        self.show_detail()

    def open_tour_panel(self):
        if self.compact:
            self.detail_open = True
            self.arrange_panels()
            viewport = getattr(self.app, "viewport", None)
            if viewport is not None:
                viewport.yview_moveto(0)

    def show_detail(self):
        code = self.tour_list.selected() if self.tour_list.rows else None
        record = self.records.get(code)
        departures = ([row for row in self.app.service.search() if row["tour_code"] == code]
                      if code is not None else [])
        if (hasattr(self, "_displayed_record") and self._displayed_record == record
                and self._departure_rows == departures):
            return
        self.remember_section()
        for child in self.detail.winfo_children():
            child.destroy()
        self.selected_code = code
        self._displayed_record = record
        self._departure_rows = departures
        if self.selected_code is None:
            ttk.Label(self.detail, text="Chọn tour để xem hồ sơ và chuẩn bị chuyến đi.",
                      style="Surface.TLabel", foreground=MUTED, wraplength=330).pack(anchor="w", pady=25)
            return
        identity = ttk.Frame(self.detail, style="Surface.TFrame")
        identity.pack(fill="x")
        ttk.Label(identity, text=f"HỒ SƠ TOUR  /  {record['code']}", style="Surface.TLabel",
                  foreground=MUTED, font=("Segoe UI", 9, "bold")).pack(side="left")
        status_badge(identity, "Đang kinh doanh" if record["active"] else "Đang ngừng",
                     "success" if record["active"] else "warning").pack(side="right")
        summary = ttk.Frame(self.detail, style="Surface.TFrame")
        summary.pack(fill="x", pady=(12, 14))
        summary.columnconfigure(0, weight=1)
        copy = ttk.Frame(summary, style="Surface.TFrame")
        copy.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        title = ttk.Label(copy, text=record["name"], font=(DISPLAY_FONT, 18, "bold"),
                          style="Surface.TLabel", foreground=INK, wraplength=300)
        title.pack(anchor="w", fill="x", pady=(0, 8))
        place = ttk.Label(copy, text=f"{record['destination']}  ·  {record['days']} ngày",
                          style="Surface.TLabel", foreground=MUTED, wraplength=300)
        place.pack(anchor="w", fill="x")
        total = sum(len(day["activities"]) for day in record["itinerary"])
        ttk.Label(copy, text=f"{total} hoạt động  ·  {len(record['services'])} dịch vụ",
                  style="Surface.TLabel", foreground=MUTED).pack(anchor="w", pady=(3, 0))
        fare = ttk.Frame(copy, style="Surface.TFrame")
        fare.pack(fill="x", pady=(12, 0))
        ttk.Label(fare, text=self.price_text(record), style="Surface.TLabel",
                  font=("Segoe UI", 18, "bold"), foreground=PRIMARY).pack(anchor="w")
        ttk.Label(fare, text="Giá vé người lớn tham khảo", style="Surface.TLabel",
                  foreground=MUTED, font=("Segoe UI", 9)).pack(anchor="w")
        self.detail_photo = hero = tk.Canvas(summary, autostyle=False, height=144, width=164,
                                             bg=SURFACE, highlightthickness=0)
        hero.grid(row=0, column=1, sticky="ne")
        hero_item = hero.create_image(0, 0, anchor="nw")
        stacked_photo = None

        def fit_summary(event):
            # Keep the actual fare and actions in the first viewport. The photograph
            # gets its own row only when text would otherwise become cramped.
            nonlocal stacked_photo
            stacked = event.width < 460
            if stacked_photo == stacked:
                return
            stacked_photo = stacked
            copy.grid_configure(row=1 if stacked else 0, column=0,
                                columnspan=2 if stacked else 1, padx=(0, 0 if stacked else 14),
                                pady=(10 if stacked else 0, 0))
            hero.grid_configure(row=0, column=0 if stacked else 1,
                                columnspan=2 if stacked else 1, sticky="ew" if stacked else "ne")
            hero.configure(height=110 if stacked else 144)

        def paint_photo(event):
            # The grid chooses the width. Feeding its pixel size back into the
            # canvas request makes an auto-sized window alternate widths.
            image = travel_photo(hero, record, (event.width, event.height), radius=10)
            hero.itemconfigure(hero_item, image=image)

        summary.bind("<Configure>", fit_summary)
        hero.bind("<Configure>", paint_photo)
        copy.bind("<Configure>", lambda event: [label.configure(wraplength=max(120, event.width))
                                               for label in (title, place)])
        actions = ttk.Frame(self.detail, style="Surface.TFrame")
        actions.pack(fill="x", pady=(0, 14))
        if self.app.session.role == "Admin":
            ttk.Button(actions, text="Chỉnh sửa Tour",
                       command=lambda: self.edit(True)).pack(side="left", padx=(0, 8))
            ttk.Button(actions, text="Tạo đợt", style="Primary.TButton",
                       command=lambda: self.create_departure(record["code"])).pack(side="left")
            more = ttk.Menubutton(actions, text="Thêm")
            more.pack(side="right")
            menu = tk.Menu(more, tearoff=False)
            menu.add_command(label="Ngừng kinh doanh" if record["active"] else "Bật kinh doanh",
                             command=lambda: self.app.guard(self.toggle))
            menu.add_separator()
            menu.add_command(label="Xóa tour", command=lambda: self.app.guard(self.delete))
            more.configure(menu=menu)
        else:
            ttk.Button(actions, text="Xem đợt khởi hành", style="Primary.TButton",
                       command=lambda: self.route("Đợt khởi hành", record["code"])).pack(side="left")
        style = ttk.Style(self)
        style.configure("Tour.TNotebook.Tab", padding=(7, 7), font=("Segoe UI", 9))
        self.sections = ttk.Notebook(self.detail, style="Tour.TNotebook")
        self.sections.pack(fill="both", expand=True)
        overview, itinerary, pricing, departures = (ttk.Frame(self.sections, style="Surface.TFrame", padding=14) for _ in range(4))
        for panel, label in ((overview, "Tổng quan"), (itinerary, "Lịch trình"),
                             (pricing, "Giá & Dịch vụ"), (departures, "Đợt khởi hành")):
            self.sections.add(panel, text=label)
        self._overview(overview, record)
        self._pricing(pricing, record)
        self._itinerary(itinerary, record)
        self._departures(departures, record)
        for tab in self.sections.tabs():
            if self.sections.tab(tab, "text") == self._section_label:
                self.sections.select(tab)
                break
        self.sections.bind("<<NotebookTabChanged>>", self.remember_section)

    def _overview(self, panel, record):
        departures = sorted((row for row in self._departure_rows if row["bookable"]),
                            key=lambda row: row["starts_at"])
        if departures:
            trip = departures[0]
            when = datetime.fromisoformat(trip["starts_at"])
            status_badge(panel, "Chuyến đang nhận khách", "success").pack(anchor="w", pady=(0, 8))
            ttk.Label(panel, text=f"{when:%d/%m/%Y · %H:%M}  /  {trip['code']}",
                      style="SurfaceTitle.TLabel").pack(anchor="w")
            ttk.Label(panel, text=f"Còn {trip['remaining']} chỗ  ·  {money(trip['price'])} / người lớn",
                      style="Surface.TLabel", foreground=MUTED).pack(anchor="w", pady=(4, 8))
            actions = ttk.Frame(panel, style="Surface.TFrame")
            actions.pack(fill="x")
            button(actions, "Đăng ký khách", lambda code=trip["code"]: self.app.guard(lambda: self.book_departure(code)), True)
            button(actions, "Xem đợt", lambda code=trip["code"]: self.app.guard(lambda: self.open_departure(code)))
            ttk.Separator(panel).pack(fill="x", pady=16)
        if not record["active"] and self.app.session.role == "Admin":
            ttk.Label(panel, text="Chuẩn bị mở bán", style="SurfaceTitle.TLabel").pack(anchor="w")
            ttk.Label(panel, text="Lưu Tour → hoàn thiện lịch trình từng ngày → kiểm tra giá và dịch vụ → bật kinh doanh → tạo đợt.",
                      style="Surface.TLabel", foreground=MUTED, wraplength=420).pack(anchor="w", pady=(4, 8))
            ttk.Button(panel, text="Hoàn thiện lịch trình", command=lambda: self.route("Lịch trình", record["code"])).pack(anchor="w", pady=(0, 12))
        ttk.Label(panel, text="Điểm dừng chính",
                  style="SurfaceTitle.TLabel").pack(anchor="w", pady=(0, 10))
        total = sum(len(day["activities"]) for day in record["itinerary"])
        ttk.Label(panel, text=f"{record['days']} ngày  ·  {total} hoạt động",
                  style="Surface.TLabel", foreground=PRIMARY).pack(anchor="w", pady=(0, 12))
        for day in record["itinerary"]:
            places = list(dict.fromkeys(item["place"] for item in day["activities"]))
            ttk.Label(panel, text=f"Ngày {day['day']} · " + " → ".join(places),
                      style="Surface.TLabel", wraplength=420).pack(anchor="w", pady=6)
        if record["itinerary"]:
            ttk.Button(panel, text="Mở lịch trình theo ngày",
                       command=lambda: self.route("Lịch trình", record["code"])).pack(anchor="w", pady=(10, 0))
        if not record["itinerary"]:
            ttk.Label(panel, text="Hoàn thiện lịch trình trước khi mở bán.",
                      style="Surface.TLabel", foreground=MUTED).pack(anchor="w", pady=8)
        key = image_key(record)
        credit = next((c for c in photo_credits() if c["key"] == key), None)
        if credit:
            ttk.Label(panel, text=f"Ảnh điểm đến · {credit['author']} · {credit['license']}",
                      style="Surface.TLabel", foreground=MUTED, font=("Segoe UI", 9), wraplength=420).pack(anchor="w", pady=(18, 0))
        else:
            ttk.Label(panel, text="Ảnh tour đang được bổ sung.", style="Surface.TLabel",
                      foreground=MUTED).pack(anchor="w", pady=(18, 0))

    def _pricing(self, panel, record):
        ttk.Label(panel, style="Surface.TLabel", text="Chính sách giá", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 8))
        if not record["price_bands"]:
            ttk.Label(panel, style="Surface.TLabel", text="Bổ sung chính sách giá trước khi mở bán.", foreground=MUTED).pack(anchor="w")
        else:
            FareCards(panel, record["price_bands"]).pack(fill="x", pady=(2, 4))
        ttk.Separator(panel).pack(fill="x", pady=14)
        ttk.Label(panel, style="Surface.TLabel", text="Dịch vụ bổ sung", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 6))
        for item in record["services"]:
            row = ttk.Frame(panel, style="Surface.TFrame", padding=(0, 8))
            row.pack(fill="x")
            row.columnconfigure(0, weight=1)
            label = ttk.Label(row, style="Surface.TLabel", text=item["name"], font=("Segoe UI", 10, "bold"),
                              wraplength=220)
            label.grid(row=0, column=0, sticky="w", padx=(0, 10))
            ttk.Label(row, style="Surface.TLabel", text=money(item["price"]), foreground=PRIMARY,
                      font=("Segoe UI", 11, "bold")).grid(row=0, column=1, sticky="e")
            ttk.Label(row, style="Surface.TLabel", text="Tính theo người" if item["unit"] == "person" else "Tính cho cả đơn",
                      foreground=MUTED).grid(row=1, column=0, sticky="w", pady=(3, 0))
            row.bind("<Configure>", lambda e, target=label: target.configure(wraplength=max(100, e.width - 150)))
            ttk.Separator(panel).pack(fill="x")
        if not record["services"]:
            ttk.Label(panel, style="Surface.TLabel", text="Tour áp dụng giá vé cơ bản.", foreground=MUTED).pack(anchor="w", pady=6)

    def _itinerary(self, panel, record):
        for day in record["itinerary"]:
            ttk.Label(panel, style="Surface.TLabel", text=f"Ngày {day['day']}", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(8, 4))
            for activity in day["activities"]:
                ttk.Label(panel, style="Surface.TLabel", text=f"{activity['start']} – {activity['end']}  {activity['place']}",
                          wraplength=380).pack(anchor="w", pady=3)
        if not record["itinerary"]:
            ttk.Label(panel, style="Surface.TLabel", text="Chuẩn bị lịch trình cho tour này.", foreground=MUTED).pack(anchor="w", pady=8)
        ttk.Button(panel, text="Mở lịch trình theo ngày", command=lambda: self.route("Lịch trình", record["code"])).pack(anchor="w", pady=14)

    def _departures(self, panel, record):
        records = self._departure_rows
        for item in records:
            when = datetime.fromisoformat(item["starts_at"])
            ttk.Label(panel, style="Surface.TLabel", text=f"{when:%d/%m/%Y · %H:%M} · {item['code']}", font=("Segoe UI", 11, "bold"), wraplength=420).pack(anchor="w", pady=(9, 3))
            ttk.Label(panel, style="Surface.TLabel", text=f"{departure_summary(item)} · {money(item['price'])}",
                      wraplength=420,
                      foreground=MUTED).pack(anchor="w", pady=(0, 7))
            actions = ttk.Frame(panel, style="Surface.TFrame")
            actions.pack(fill="x")
            button(actions, "Xem đợt", lambda code=item["code"]: self.app.guard(lambda: self.open_departure(code)))
            if item["bookable"]:
                button(actions, "Đăng ký khách", lambda code=item["code"]: self.app.guard(lambda: self.book_departure(code)), True)
            ttk.Separator(panel).pack(fill="x", pady=8)
        if not records:
            hint = ("Chưa có chuyến. Tạo đợt để chuẩn bị mở bán." if self.app.session.role == "Admin"
                    else "Tour này chưa có đợt khởi hành trong hệ thống.")
            ttk.Label(panel, style="Surface.TLabel", text=hint, wraplength=380, foreground=MUTED).pack(anchor="w", pady=8)
        ttk.Button(panel, text="Mở đợt khởi hành", command=lambda: self.route("Đợt khởi hành", record["code"])).pack(anchor="w", pady=14)

    def open_departure(self, code):
        if not any(row["code"] == code for row in self.app.service.search()):
            raise ValueError("Đợt không còn trong danh sách. Làm mới hồ sơ Tour để xem dữ liệu mới nhất.")
        page = self.app.show("Đợt khởi hành")
        if page is not None:
            page.open_departure(code)

    def book_departure(self, code):
        if not any(row["code"] == code for row in self.app.service.available_departures()):
            raise ValueError("Đợt không còn nhận đăng ký. Mở đợt để kiểm tra tình trạng mới nhất.")
        return self.app.show_booking(code)

    def edit(self, existing):
        # Một bản nháp tại một thời điểm, kể cả khi tác vụ được gọi lại bằng mã.
        if self.editor is not None:
            return self.editor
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
        dialog = InlineEditor(self, f"Chỉnh sửa Tour · {record['code']}" if existing else "Thêm Tour")
        sections = ttk.Notebook(dialog.body)
        sections.pack(fill="both", expand=True)
        basic, pricing, extras = (ttk.Frame(sections, padding=10) for _ in range(3))
        for title, panel in (("Thông tin cơ bản", basic), ("Chính sách giá", pricing), ("Dịch vụ", extras)):
            sections.add(panel, text=title)
        places = {p["name"].casefold(): p for p in self.app.service.list_destinations()}
        destinations = sorted({r["destination"] for r in self.records.values()} | {p["name"] for p in places.values()})
        entries = {
            "code": field(basic, "Mã Tour", record["code"]),
            "name": field(basic, "Tên Tour", record["name"]),
            "destination": field(
                basic, "Chọn hoặc nhập điểm đến", record["destination"], "editable", destinations
            ),
            "days": field(basic, "Thời lượng (ngày)", record["days"]),
        }
        picker = entries["destination"]
        picker.bind("<KeyRelease>", lambda event: picker.configure(
            values=[name for name in destinations if picker.get().strip().casefold() in name.casefold()]))
        if existing:
            entries["code"].configure(state="disabled")
        active = field(basic, "Đang kinh doanh", record["active"], "check")
        ttk.Label(
            basic,
            text="Tour mới có thể lưu ở trạng thái ngừng. Hoàn thiện trang Lịch trình trước khi kích hoạt.",
            style="Muted.TLabel",
            wraplength=650,
        ).pack(anchor="w", pady=8)
        bands = record["price_bands"]
        for band in bands:
            band.setdefault("is_adult", band["min_age"] <= 18 <= band["max_age"])
        band_table = list_editor(
            pricing,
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
        ttk.Label(pricing, style="Muted.TLabel", wraplength=580,
                  text="Mốc 130 ở nhóm người lớn cuối cùng nghĩa là không giới hạn tuổi tối đa.").pack(anchor="w", pady=4)
        service_table = list_editor(
            extras,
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
                expected_revision=record.get("expected_revision"),
                destination_id=places.get(values["destination"].casefold(), {}).get("code"),
                price_bands=bands,
                services=record["services"],
                itinerary=record["itinerary"],
                active=active.get(),
            )
            dialog.saved_code = values["code"]

        dialog.commit(save)
        dialog.entries, dialog.bands, dialog.services = entries, band_table, service_table
        entries["name" if existing else "code"].focus_set()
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
        self.editor = None
        self.record = None
        self.selected_activity = None
        self.activity_cards = {}
        self._empty_day = None
        self._rendered_day = 1
        self.days = tk.StringVar(value="1")
        self.workspace = ttk.Frame(self)
        self.workspace.pack(fill="both", expand=True)
        title = ttk.Frame(self.workspace)
        title.pack(fill="x", pady=(0, 8))
        heading = ttk.Label(title, text="Lịch trình", style="Title.TLabel")
        heading.pack(side="left")
        tools = ttk.Frame(title)
        tools.pack(side="right")
        self.mode_button = ttk.Button(tools, text="Bảng chi tiết", command=self.toggle_view)
        self.mode_button.pack(side="right")
        self.export_button = ttk.Button(tools, text="Xuất chương trình", command=lambda: app.guard(self.export_program))
        self.export_button.pack(side="right", padx=6)
        controls = ttk.Frame(self.workspace, style="Card.TFrame", padding=12)
        controls.pack(fill="x", pady=(8, 16))
        self.tour_photo = ttk.Label(controls, style="Surface.TLabel")
        self.tour_photo.pack(side="left", padx=(0, 14))
        chooser = ttk.Frame(controls, style="Surface.TFrame")
        chooser.pack(side="left", fill="x", expand=True)
        self.tour = ttk.Combobox(chooser, state="readonly")
        self.tour.pack(fill="x")
        self.tour_facts = ttk.Label(chooser, style="Surface.TLabel", foreground=MUTED, wraplength=500)
        self.tour_facts.pack(anchor="w", fill="x", pady=(8, 0))
        chooser.bind("<Configure>", lambda event: self.tour_facts.configure(wraplength=max(160, event.width)))
        self.tour.bind("<<ComboboxSelected>>", lambda event: self.load())
        if app.session.role == "Admin":
            more = ttk.Menubutton(tools, text="Quản lý ngày")
            more.pack(side="right", padx=(0, 8))
            menu = tk.Menu(more, tearoff=False)
            menu.add_command(label="Thêm ngày", command=lambda: app.guard(self.add_day))
            menu.add_command(label="Xóa ngày cuối", command=lambda: app.guard(self.remove_day))
            menu.add_command(label="Phân tích lịch trình", command=lambda: app.guard(self.analyze_itinerary))
            more.configure(menu=menu)
        def fit_toolbar(event):
            stack = event.width < heading.winfo_reqwidth() + tools.winfo_reqwidth() + 16
            heading.pack_configure(side="top" if stack else "left", anchor="w")
            tools.pack_configure(side="top" if stack else "right", anchor="w",
                                 pady=(8 if stack else 0, 0))
        title.bind("<Configure>", fit_toolbar)
        self.day_bar = ttk.Frame(self.workspace)
        self.day_bar.pack(fill="x", pady=(0, 12))
        self.day_tabs = ttk.Notebook(self.day_bar, height=1)
        self.day_tabs.pack(fill="x")
        self.day_tabs.bind("<<NotebookTabChanged>>", self.day_changed)
        self.day_picker = ttk.Combobox(self.day_bar, state="readonly")
        self.day_picker.bind("<<ComboboxSelected>>", lambda _: self.select_day(self.day_picker.current() + 1))
        self.day_bar.bind("<Configure>", self.fit_days)
        self.board = ttk.Frame(self.workspace)
        self.board.pack(fill="both", expand=True)
        self.board.columnconfigure(0, weight=6, minsize=260)
        self.board.columnconfigure(1, weight=4, minsize=290)
        self.board.rowconfigure(1, weight=1)
        self.compact = False
        self.edit_open = False
        self.view_button = ttk.Button(self.workspace, text="Chi tiết hoạt động", command=self.toggle_activity_panel)
        self.day_header = day_heading = ttk.Frame(self.board)
        day_heading.grid(row=0, column=0, sticky="ew", padx=(0, 18), pady=(0, 10))
        self.day_heading = ttk.Label(day_heading, font=("Segoe UI", 12, "bold"))
        self.day_heading.pack(side="left")
        if app.session.role == "Admin":
            add_activity = ttk.Button(day_heading, text="Thêm hoạt động",
                                      command=lambda: app.guard(lambda: self.activity(False)))
            add_activity.pack(side="right")
            def fit_day_heading(event):
                stack = event.width < self.day_heading.winfo_reqwidth() + add_activity.winfo_reqwidth() + 12
                self.day_heading.pack_configure(side="top" if stack else "left", anchor="w")
                add_activity.pack_configure(side="top" if stack else "right", anchor="w",
                                            pady=(6 if stack else 0, 0))
            day_heading.bind("<Configure>", fit_day_heading)
        self.day_span = ttk.Label(self.workspace, style="Muted.TLabel", wraplength=420)
        self.day_span.pack(before=self.board, fill="x", pady=(0, 10))
        self.day_span.bind("<Configure>", lambda e: self.day_span.configure(wraplength=max(160, e.width)))
        self.timeline = ttk.Frame(self.board)
        self.timeline.grid(row=1, column=0, sticky="nsew", padx=(0, 18))
        self.activity_detail = ttk.Frame(self.board, padding=(14, 0, 0, 0))
        self.activity_detail.grid(row=0, column=1, rowspan=2, sticky="nsew")
        self.detail_table = ttk.Frame(self.workspace)
        tools = ttk.Frame(self.detail_table)
        tools.pack(fill="x", pady=(0, 6))
        self.compare_rows = tk.BooleanVar(master=self, value=False)
        ttk.Checkbutton(tools, text="Giữ bảng khi chọn dòng", variable=self.compare_rows).pack(side="left")
        self.open_row = ttk.Button(tools, text="Mở hoạt động", command=self.open_table_row, state="disabled")
        self.open_row.pack(side="right")
        self.table = DataTable(self.detail_table, [
            ("day", "Ngày"), ("start", "Bắt đầu"), ("end", "Kết thúc"),
            ("place", "Điểm tham quan"), ("description", "Nội dung")], 8)
        self.table.pack(fill="both", expand=True)
        self.table.tree.bind("<<TreeviewSelect>>", self.table_selected)
        self.table.tree.bind("<Return>", self.open_table_row)
        self.table.tree.bind("<Double-1>", self.open_table_row)
        self.row_preview = ttk.Label(self.detail_table, wraplength=560, justify="left")
        self.row_preview.pack(fill="x")
        self.detail_table.bind("<Configure>", lambda e: self.row_preview.configure(wraplength=max(160, e.width - 8)))
        footer = ttk.LabelFrame(self.workspace, text="Tuyến tham quan trong ngày", padding=8)
        footer.pack(fill="x", pady=(16, 0))
        self.canvas = tk.Canvas(footer, autostyle=False, height=110, bg=SURFACE, highlightthickness=0)
        self.canvas.pack(fill="x")
        route_scroll = ttk.Scrollbar(footer, orient="horizontal", command=self.canvas.xview)
        route_scroll.pack(fill="x")
        self.canvas.configure(xscrollcommand=route_scroll.set)
        self.canvas.bind("<Configure>", lambda event: self.draw())
        self.refresh()
        self.bind("<Configure>", self.responsive, add="+")

    def responsive(self, event=None):
        compact = self.winfo_width() < 850
        if self.compact != compact:
            self.compact = compact
            self.arrange_activity()

    def fit_days(self, event=None):
        """Đổi sang bộ chọn khi một hàng tab không còn đủ chỗ."""
        if self.day_bar.winfo_width() < 2:
            return
        condensed = self.day_tabs.winfo_reqwidth() > self.day_bar.winfo_width()
        visible, hidden = (self.day_picker, self.day_tabs) if condensed else (self.day_tabs, self.day_picker)
        if not visible.winfo_manager():
            hidden.pack_forget()
            visible.pack(fill="x")

    def navigation_state(self):
        return (self.record["code"] if self.record else None, int(self.days.get()),
                bool(self.detail_table.winfo_manager()), self.compare_rows.get())

    def restore_navigation(self, state):
        code, day, table, compare = state
        if code not in self.records:
            return
        self.select_tour(code)
        if 1 <= day <= len(self.record["itinerary"]):
            self.select_day(day)
        self.compare_rows.set(compare)
        if table:
            self.toggle_view()

    def toggle_activity_panel(self):
        if self.edit_open and not self.can_leave():
            return
        self.edit_open = not self.edit_open
        self.arrange_activity()

    def arrange_activity(self):
        if not self.board.winfo_manager():
            self.view_button.pack_forget()
            return
        if self.compact:
            self.view_button.pack(before=self.board, anchor="w", pady=(0, 8))
            self.view_button.configure(text="‹ Dòng thời gian" if self.edit_open else "Chi tiết hoạt động")
            self.board.columnconfigure(0, weight=1, minsize=0)
            self.board.columnconfigure(1, weight=0, minsize=0)
            if self.edit_open:
                self.day_header.grid_remove()
                self.timeline.grid_remove()
                self.activity_detail.grid(row=0, column=0, rowspan=2, sticky="nsew")
            else:
                self.activity_detail.grid_remove()
                self.day_header.grid(row=0, column=0, sticky="ew", padx=0)
                self.timeline.grid(row=1, column=0, sticky="nsew", padx=0)
        else:
            self.view_button.pack_forget()
            self.board.columnconfigure(0, weight=6, minsize=260)
            self.board.columnconfigure(1, weight=4, minsize=290)
            self.day_header.grid(row=0, column=0, sticky="ew", padx=(0, 16))
            self.timeline.grid(row=1, column=0, sticky="nsew", padx=(0, 16))
            self.activity_detail.grid(row=0, column=1, rowspan=2, sticky="nsew")

    def can_leave(self):
        if self.editor is None:
            return True
        current = {key: entry.get().strip() for key, entry in self.editor.entries.items()}
        return current == self.editor.initial or messagebox.askyesno(
            "Đang chỉnh sửa", "Bỏ các thay đổi hoạt động chưa lưu để tiếp tục?",
            parent=self.app.root)

    def close_editor(self):
        if self.editor is not None:
            self.editor.destroy()
            self.editor = None

    def select_tour(self, code):
        if code in self.records:
            self.tour.set(f"{code} · {self.records[code]['name']}")
            self.load()

    def refresh(self):
        self.records = {r["code"]: r for r in self.app.service.list_tours()}
        self.tour.configure(values=[f"{r['code']} · {r['name']}" for r in self.records.values()])
        if self.records and self.tour.get().split(" · ")[0] not in self.records:
            self.tour.current(0)
        self.load()

    def load(self):
        if not self.can_leave():
            if self.record:
                self.tour.set(f"{self.record['code']} · {self.record['name']}")
            return
        self.close_editor()
        code = self.tour.get().split(" · ")[0]
        previous = int(self.days.get()) if self.record and self.record["code"] == code else 1
        self.record = deepcopy(self.records.get(code))
        self.tour_photo.configure(image=travel_photo(self.tour_photo, self.record or {}, (104, 68), radius=12))
        if self.record:
            locked = sum(d["tour_code"] == code and bool(d.get("snapshot"))
                         for d in self.app.service.search())
            total = sum(len(day["activities"]) for day in self.record["itinerary"])
            text = f"Lịch trình mẫu · {self.record['days']} ngày · {total} hoạt động"
            if locked:
                text += f" · {locked} đợt giữ bản chốt"
            self.tour_facts.configure(text=text)
        else:
            self.tour_facts.configure(text="Chọn tour để chuẩn bị lịch trình.")
        itinerary = self.record["itinerary"] if self.record else []
        labels = [f"Ngày {d['day']} · {len(d['activities'])} điểm" for d in itinerary]
        self.day_picker.configure(values=labels)
        tabs = self.day_tabs.tabs()
        for tab in tabs[len(labels):]:
            self.day_tabs.nametowidget(tab).destroy()
        for index, label in enumerate(labels):
            if index >= len(tabs):
                self.day_tabs.add(ttk.Frame(self.day_tabs), text=label)
            elif self.day_tabs.tab(index, "text") != label:
                self.day_tabs.tab(index, text=label)
        self.after_idle(self.fit_days)
        day = min(max(1, previous), max(1, len(itinerary)))
        self.days.set(str(day))
        if itinerary:
            self.day_tabs.select(day - 1)
        self.table.tree.selection_remove(*self.table.tree.selection())
        self.row_preview.configure(text="")
        self.open_row.configure(state="disabled")
        self.table.fill((f"{i}-{j}", (d["day"], a["start"], a["end"], a["place"], a["description"]))
                        for i, d in enumerate(itinerary) for j, a in enumerate(d["activities"]))
        self.render_timeline()

    def day_changed(self, event=None):
        if not self.day_tabs.tabs():
            return
        selected = self.day_tabs.index(self.day_tabs.select()) + 1
        if selected != int(self.days.get()):
            self.days.set(str(selected))
            self.render_timeline()

    def select_day(self, day):
        self.days.set(str(day))
        self.render_timeline()

    def analyze_itinerary(self):
        from gui.itinerary_analysis import analysis_dialog
        return analysis_dialog(self)

    def day_activities(self):
        if not self.record:
            return []
        day = int(self.days.get())
        return next((d["activities"] for d in self.record["itinerary"] if d["day"] == day), [])

    def render_timeline(self):
        day = int(self.days.get() or 1)
        if not self.can_leave():
            self.days.set(str(self._rendered_day))
            self.day_tabs.select(self._rendered_day - 1)
            self.day_picker.current(self._rendered_day - 1)
            return
        self.close_editor()
        self._rendered_day = day
        if self.day_tabs.tabs():
            self.day_picker.current(day - 1)
        if self.day_tabs.tabs() and self.day_tabs.index(self.day_tabs.select()) != day - 1:
            self.day_tabs.select(day - 1)
        activities = self.day_activities()
        # Reuse timeline rows while editing the same day. Their event bindings
        # address the day and row index, even if the activities are re-sorted.
        keys = {f"{day - 1}-{i}" for i in range(len(activities))}
        for key, card in list(self.activity_cards.items()):
            if key not in keys:
                card.master.destroy()
                del self.activity_cards[key]
        if activities and self._empty_day is not None:
            self._empty_day.destroy()
            self._empty_day = None
        self.day_heading.configure(text=f"Ngày {day} · {len(activities)} hoạt động")
        if activities:
            first = min(item["start"] for item in activities)
            last = max(item["end"] for item in activities)
            self.day_span.configure(text=f"{first} – {last}  ·  Chọn hoạt động để xem nội dung và điều chỉnh")
        else:
            self.day_span.configure(text="Bắt đầu bằng một hoạt động trong ngày.")
        for index, item in enumerate(activities):
            key = f"{day - 1}-{index}"
            hours = f"{item['start']} – {item['end']}"
            if key in self.activity_cards:
                labels = self.activity_cards[key].winfo_children()
                for label, value in zip(labels, (hours, item["place"], item["description"])):
                    if label.cget("text") != value:
                        label.configure(text=value)
                continue
            row = ttk.Frame(self.timeline)
            row.pack(fill="x")
            rail = tk.Canvas(row, autostyle=False, width=40, height=110,
                             bg=BACKGROUND, highlightthickness=0)
            rail.pack(side="left", fill="y")
            rail.create_line(15, 0, 15, 1000, fill=SECONDARY, width=2)
            rail.create_oval(4, 14, 26, 36, fill=PRIMARY, outline=PRIMARY)
            rail.create_text(15, 25, text=str(index + 1), fill=SURFACE, font=("Segoe UI", 9, "bold"))
            card = tk.Frame(row, autostyle=False, bg=SURFACE, padx=16, pady=14,
                            highlightbackground=BORDER, highlightthickness=1,
                            cursor="hand2", takefocus=True)
            card.pack(side="left", fill="both", expand=True, pady=(0, 10))
            self.activity_cards[key] = card
            for text, font, color in [
                (hours, ("Segoe UI", 10, "bold"), BLUE),
                (item["place"], ("Segoe UI", 12, "bold"), INK),
                (item["description"], ("Segoe UI", 10), MUTED),
            ]:
                label = tk.Label(card, autostyle=False, text=text, font=font, fg=color,
                                 bg=SURFACE, anchor="w", justify="left", wraplength=240)
                label.pack(fill="x", pady=(0, 5))
                label.bind("<Button-1>", lambda event, selected=key: self.select_activity(selected))
            card.bind("<Button-1>", lambda event, selected=key: self.select_activity(selected))
            card.bind("<Return>", lambda event, selected=key: self.select_activity(selected))
            card.bind("<space>", lambda event, selected=key: self.select_activity(selected))
            card.bind("<Enter>", lambda event, selected=key: self.hover_activity(selected, True))
            card.bind("<Leave>", lambda event, selected=key: self.hover_activity(selected, False))
            card.bind("<Configure>", lambda event, target=card: self.wrap_card(event, target))
        if not activities and self._empty_day is None:
            hint = ("Chọn Thêm hoạt động để lập lịch cho ngày này." if self.app.session.role == "Admin"
                    else "Ngày này chưa có hoạt động trong lịch trình mẫu.")
            self._empty_day = ttk.Label(self.timeline, text=hint, foreground=MUTED, wraplength=240)
            self._empty_day.pack(anchor="w", pady=20)
        self.selected_activity = f"{day - 1}-0" if activities else None
        self.show_activity()
        self.draw()

    @staticmethod
    def wrap_card(event, card):
        for child in card.winfo_children():
            child.configure(wraplength=max(150, event.width - 38))

    def show_activity(self):
        for child in self.activity_detail.winfo_children():
            child.destroy()
        if not self.selected_activity:
            ttk.Label(self.activity_detail, text="Hoạt động trong ngày",
                      font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 12))
            ttk.Label(self.activity_detail, text="Chọn một thẻ để đọc nội dung hoặc nhập hoạt động mới.",
                      foreground=MUTED, wraplength=280).pack(anchor="w")
            return
        day, index = map(int, self.selected_activity.split("-"))
        item = self.record["itinerary"][day]["activities"][index]
        ttk.Label(self.activity_detail, text="Chi tiết hoạt động",
                  font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 12))
        ttk.Label(self.activity_detail, text=item["place"], font=("Segoe UI", 14, "bold"),
                  wraplength=270).pack(anchor="w", pady=(0, 8))
        ttk.Label(self.activity_detail, text=f"{item['start']} – {item['end']}", foreground=BLUE).pack(anchor="w")
        ttk.Label(self.activity_detail, text=item["description"], wraplength=270).pack(anchor="w", pady=10)
        if self.app.session.role == "Admin":
            ttk.Button(self.activity_detail, text="Chỉnh sửa hoạt động", style="Primary.TButton",
                       command=lambda key=self.selected_activity: self.activity(True, key=key)).pack(anchor="w", pady=8)
        self.highlight_activity()

    def highlight_activity(self):
        for key, card in self.activity_cards.items():
            RecordList._paint(card, SELECTED if key == self.selected_activity else SURFACE)
            card.configure(highlightbackground=PRIMARY if key == self.selected_activity else BORDER,
                           highlightthickness=2 if key == self.selected_activity else 1)

    def hover_activity(self, key, active):
        if key != self.selected_activity:
            RecordList._paint(self.activity_cards[key], PALE if active else SURFACE)

    def select_activity(self, key):
        if key == self.selected_activity and self.editor is not None:
            return self.editor
        if not self.can_leave():
            return None
        self.close_editor()
        day, _ = map(int, key.split("-"))
        if int(self.days.get()) != day + 1:
            self.days.set(str(day + 1))
            self.render_timeline()
        self.selected_activity = key
        self.table.tree.selection_set(key)
        self.highlight_activity()
        if self.app.session.role == "Admin":
            return self.activity(True)
        self.show_activity()
        return None

    def table_selected(self, event=None):
        selection = self.table.tree.selection()
        self.open_row.configure(state="normal" if selection else "disabled")
        if not self.detail_table.winfo_ismapped() or not selection:
            return
        if self.compare_rows.get():
            day, start, end, place, detail = self.table.tree.item(selection[0], "values")
            self.row_preview.configure(text=f"Ngày {day} · {start} – {end} · {place}\n{detail}")
        else:
            self.open_table_row()

    def open_table_row(self, event=None):
        selection = self.table.tree.selection()
        if self.detail_table.winfo_manager() and selection:
            self.edit_open = self.compact
            self.toggle_view()
            self.select_activity(selection[0])
        return "break"

    def toggle_view(self):
        if not self.can_leave():
            return
        self.close_editor()
        if self.board.winfo_manager():
            self.board.pack_forget()
            self.detail_table.pack(fill="both", expand=True, before=self.canvas.master)
            self.mode_button.configure(text="Dòng thời gian")
        else:
            self.detail_table.pack_forget()
            self.board.pack(fill="both", expand=True, before=self.canvas.master)
            self.mode_button.configure(text="Bảng chi tiết")
            if self.selected_activity:
                self.show_activity()
        self.arrange_activity()

    def draw(self):
        self.canvas.delete("all")
        places = [a["place"] for a in self.day_activities()]
        if not places:
            self.canvas.create_text(16, 35, anchor="w", text="Tuyến trong ngày sẽ hiện khi có hoạt động.", fill=MUTED)
        width = max(self.canvas.winfo_width(), 170 * len(places))
        self.canvas.configure(scrollregion=(0, 0, width, 110))
        for index, place in enumerate(places):
            x = 85 + index * (width - 170) / max(1, len(places) - 1)
            if index:
                self.canvas.create_line(previous + 14, 30, x - 14, 30, width=2, fill=BLUE, arrow="last")
            self.canvas.create_oval(x - 12, 18, x + 12, 42, fill=BLUE, outline="")
            self.canvas.create_text(x, 30, text=str(index + 1), fill="white")
            self.canvas.create_text(x, 52, anchor="n", text=place, width=148, fill=INK, tags=("route_place",))
            previous = x
        bounds = self.canvas.bbox("all")
        if bounds:
            height = max(100, bounds[3] + 8)
            self.canvas.configure(height=height, scrollregion=(0, 0, width, height))

    def export_program(self):
        if self.record is None:
            raise ValueError("Hãy chọn một Tour để xuất chương trình.")
        return export_program(self.app, tour_code=self.record["code"])

    def persist(self, draft, *, select_day=None):
        self.app.service.save_tour(**draft)
        self.close_editor()
        if select_day is not None:
            self.days.set(str(select_day))
        self.refresh()

    def add_day(self):
        if not self.record:
            raise ValueError("Hãy tạo và chọn một Tour.")
        if not self.can_leave():
            return
        draft = deepcopy(self.record)
        draft["itinerary"].append({"day": len(draft["itinerary"]) + 1, "activities": []})
        self.persist(draft, select_day=len(draft["itinerary"]))

    def remove_day(self):
        if not self.record or not self.record["itinerary"]:
            raise ValueError("Chưa có ngày để xóa.")
        if not self.can_leave():
            return
        if messagebox.askyesno("Xóa ngày", "Xóa ngày cuối và các hoạt động của ngày đó?", parent=self.app.root):
            draft = deepcopy(self.record)
            draft["itinerary"].pop()
            self.persist(draft)

    def activity(self, existing, *, key=None):
        if not self.record or not self.record["itinerary"]:
            raise ValueError("Thêm ngày lịch trình trước khi thêm hoạt động.")
        if not self.can_leave():
            return self.editor
        self.close_editor()
        if existing:
            if key is None:
                key = self.table.selected() if self.table.tree.selection() else self.selected_activity
            if not key:
                raise ValueError("Chọn một hoạt động để chỉnh sửa.")
            day_index, index = map(int, key.split("-"))
            if int(self.days.get()) != day_index + 1:
                self.days.set(str(day_index + 1))
                self.render_timeline()
            self.selected_activity = key
            current = self.record["itinerary"][day_index]["activities"][index]
        else:
            day_index, index = int(self.days.get()) - 1, None
            current = {}
        for child in self.activity_detail.winfo_children():
            child.destroy()
        editor = ttk.Frame(self.activity_detail)
        editor.pack(fill="both", expand=True)
        self.editor = editor
        ttk.Label(editor, text="Sửa hoạt động" if existing else "Thêm hoạt động",
                  font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(0, 10))
        actions = ttk.Frame(editor)
        actions.pack(fill="x")
        editor.save_button = ttk.Button(actions, text="Lưu hoạt động", style="Primary.TButton")
        editor.save_button.pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="Hủy", command=self.cancel_activity).pack(side="left")
        editor.error = ttk.Label(editor, foreground=DANGER, wraplength=270)
        editor.error.pack(fill="x", pady=6)
        editor.entries = {}
        for key, label, default in [
            ("start", "Bắt đầu * · chọn hoặc nhập HH:MM", "08:00"),
            ("end", "Kết thúc * · chọn hoặc nhập HH:MM", "10:00"),
            ("place", "Điểm tham quan", ""),
            ("description", "Nội dung", ""),
        ]:
            editor.entries[key] = (
                field(editor, label, current.get(key, default), "editable", QUARTER_HOURS)
                if key in ("start", "end") else field(editor, label, current.get(key, default))
            )
            if key == "end":
                editor.time_warning = ttk.Label(editor, foreground=WARNING, wraplength=270)
                editor.time_warning.pack(fill="x", pady=(2, 6))

        def read_time(key):
            try:
                return time.fromisoformat(editor.entries[key].get().strip())
            except ValueError:
                title = "bắt đầu" if key == "start" else "kết thúc"
                raise ValueError(f"Giờ {title} không hợp lệ. Chọn giờ hoặc nhập HH:MM, ví dụ 07:35.") from None

        def check_times(event=None):
            editor.time_warning.configure(text="")
            if any(len(editor.entries[key].get().strip()) < 5 for key in ("start", "end")):
                return
            try:
                schedule = LichTrinh("preview", self.record["code"])
                for position, item in enumerate(self.record["itinerary"][day_index]["activities"]):
                    if existing and position == index:
                        continue
                    schedule.them_hoat_dong(HoatDongLichTrinh(
                        str(position), "preview", day_index + 1, time.fromisoformat(item["start"]),
                        time.fromisoformat(item["end"]), item["place"], item["description"]))
                candidate = HoatDongLichTrinh(
                    "draft", "preview", day_index + 1,
                    read_time("start"), read_time("end"), "Hoạt động", "Kiểm tra giờ")
                if schedule.kiem_tra_trung_thoi_gian(candidate):
                    editor.time_warning.configure(text="Khoảng giờ đang trùng một hoạt động trong ngày.")
            except ValueError as exc:
                editor.time_warning.configure(text=str(exc))
        for key in ("start", "end"):
            editor.entries[key].bind("<<ComboboxSelected>>", check_times)
            editor.entries[key].bind("<KeyRelease>", check_times)
            editor.entries[key].bind("<FocusOut>", check_times)
        editor.check_times = check_times
        check_times()
        editor.initial = {key: entry.get().strip() for key, entry in editor.entries.items()}
        if existing:
            ttk.Button(editor, text="Xóa hoạt động", command=lambda: self.app.guard(self.remove_activity)).pack(anchor="w", pady=12)

        def save():
            try:
                for key in ("start", "end"):
                    read_time(key)
                value = {key: entry.get().strip() for key, entry in editor.entries.items()}
                draft = deepcopy(self.record)
                activities = draft["itinerary"][day_index]["activities"]
                if existing:
                    activities[index] = value
                else:
                    activities.append(value)
                activities.sort(key=lambda item: item["start"])
                self.persist(draft)
                saved_index = activities.index(value)
                self.selected_activity = f"{day_index}-{saved_index}"
                self.table.tree.selection_set(self.selected_activity)
                self.show_activity()
                if hasattr(self.app, "toast"):
                    self.app.toast("Đã lưu hoạt động")
            except (ValueError, KeyError, TypeError, OSError) as exc:
                editor.error.configure(text=str(exc))
        editor.save_button.configure(command=save)
        self.highlight_activity()
        self.edit_open = True
        self.arrange_activity()
        viewport = getattr(self.app, "viewport", None)
        if viewport is not None:
            viewport.yview_moveto(0)
        editor.entries["place"].focus_set()
        return editor

    def cancel_activity(self):
        if self.can_leave():
            self.close_editor()
            self.show_activity()

    def remove_activity(self):
        key = self.selected_activity
        if not key:
            raise ValueError("Chọn một hoạt động để xóa.")
        day, index = map(int, key.split("-"))
        if messagebox.askyesno("Xóa hoạt động", "Xóa hoạt động đang chọn?", parent=self.app.root):
            draft = deepcopy(self.record)
            draft["itinerary"][day]["activities"].pop(index)
            self.persist(draft)
