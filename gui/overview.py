"""Bàn điều hành. Mọi chỉ số, cảnh báo và liên kết đều lấy từ cùng bộ dữ liệu."""

from datetime import datetime
import tkinter as tk
from tkinter import ttk

from gui.design import (BODY_FONT, BORDER, INFO, MUTED, PRIMARY, SELECTED, SURFACE, TEXT,
                        WARNING, status_badge)
from gui.travel_images import travel_photo
from gui.widgets import button, departure_summary, money, navigation_icon, wrapped_label

WEEK = ("Thứ hai", "Thứ ba", "Thứ tư", "Thứ năm", "Thứ sáu", "Thứ bảy", "Chủ nhật")


def surface(parent, **options):
    return ttk.Frame(parent, style="Surface.TFrame", **options)


def line(parent, text, *, color=TEXT, bold=False, size=10):
    font = (BODY_FONT, size, "bold" if bold else "normal")
    label = wrapped_label(parent, text, font=font, foreground=color)
    label.pack_configure(pady=1)
    return label


def section(parent, title, action="", command=None):
    row = surface(parent)
    row.pack(fill="x", pady=(0, 9))
    if action:
        ttk.Button(row, style="Quiet.TButton", text=action, command=command).pack(side="right")
    line(row, title, size=13, bold=True)


def rule(parent):
    tk.Frame(parent, autostyle=False, height=1, bg=BORDER).pack(fill="x", pady=11)


def picture(parent, record):
    photo = ttk.Label(parent, style="Surface.TLabel")
    photo.configure(image=travel_photo(photo, record, (65, 56), radius=9))
    photo.pack(side="left", anchor="n", padx=(0, 10))


class Overview(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self.admin = app.session.role == "Admin"
        now = app.service.now()
        self.tours = [tour for tour in app.service.list_tours() if tour["active"]]
        upcoming = sorted((d for d in app.service.search() if d["status"] != "cancelled"
                           and datetime.fromisoformat(d["starts_at"]) > now), key=lambda d: d["starts_at"])
        self.trips = {d["code"]: d for d in upcoming}
        self.warnings = [d for d in upcoming if d["capacity_warning"]]
        orders = app.service.list_bookings()
        confirmed = [b for b in orders if b["status"] == "confirmed"]

        def departure_time(order):
            return self.trips.get(order["departure_code"], {}).get("starts_at", "")

        self.pending = sorted((b for b in orders if b["cancel_request"] or b.get("reduction_request")),
                              key=departure_time)
        self.preparing = sorted((b for b in confirmed if not b["cancel_request"] and not b.get("reduction_request")
                                 and b["departure_code"] in self.trips), key=departure_time)
        self.heading(now)
        self.metrics(len(confirmed), sum(d["bookable"] for d in upcoming))
        board = ttk.Frame(self)
        board.pack(fill="x")
        schedule = ttk.Frame(board, style="Card.TFrame", padding=(16, 14))
        work = ttk.Frame(board)
        board.columnconfigure(0, weight=7, uniform="desk")
        board.columnconfigure(1, weight=5, uniform="desk")
        schedule.grid(row=0, column=0, sticky="new", padx=(0, 7))
        work.grid(row=0, column=1, sticky="new", padx=(7, 0))

        def arrange(event):
            stacked = event.width < max(785, self.winfo_fpixels("475p"))
            board.columnconfigure(1, weight=0 if stacked else 5, uniform="" if stacked else "desk")
            schedule.grid_configure(padx=(0, 0 if stacked else 7))
            work.grid_configure(row=int(stacked), column=int(not stacked), padx=(0 if stacked else 7, 0),
                                pady=(12 if stacked else 0, 0))

        board.bind("<Configure>", arrange)
        self.schedule(schedule, upcoming)
        self.tasks(work)
        if not upcoming and self.tours:
            self.suggestions(work)

    def heading(self, now):
        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(2, 16))
        intro = ttk.Frame(bar)
        intro.grid(row=0, column=0, sticky="w")
        bar.columnconfigure(0, weight=1)
        title = "Điều hành hôm nay" if self.admin else "Tiếp nhận hôm nay"
        ttk.Label(intro, text=title, style="Title.TLabel").pack(anchor="w")
        ttk.Label(intro, text=f"{WEEK[now.weekday()]}, ngày {now:%d tháng %m năm %Y}",
                  style="Muted.TLabel").pack(anchor="w", pady=(2, 0))
        actions = ttk.Frame(bar)
        actions.grid(row=0, column=1, sticky="e")
        if self.admin:
            more = ttk.Menubutton(actions, text="Thao tác nhanh")
            menu = tk.Menu(more, tearoff=False)
            menu.add_command(label="Tạo tour", command=lambda: self.app.guard(
                lambda: self.app.show("Quản lý Tour").edit(False)))
            menu.add_command(label="Tạo đợt khởi hành", command=self.create_trip)
            menu.add_command(label="Xem báo cáo", command=lambda: self.app.show("Thống kê"))
            more.configure(menu=menu)
            more.pack(side="left")
        ttk.Button(actions, text="Tra cứu chuyến", command=self.app.open_trip_search).pack(side="left", padx=8)
        ttk.Button(actions, text="Đăng ký Tour", style="Primary.TButton",
                   command=self.app.show_booking).pack(side="left")

        def wrap(event):
            narrow = intro.winfo_reqwidth() + actions.winfo_reqwidth() + 15 > event.width
            actions.grid_configure(row=int(narrow), column=int(not narrow), sticky="w" if narrow else "e",
                                   pady=(8 if narrow else 0, 0))

        bar.bind("<Configure>", wrap)

    def create_trip(self):
        self.app.guard(lambda: self.app.show("Đợt khởi hành").create())

    def metrics(self, confirmed, open_count):
        strip = ttk.Frame(self)
        strip.pack(fill="x", pady=(0, 14))
        values = (("Tour hoạt động", len(self.tours), 1, INFO, "#E7F0FF"),
                  ("Chuyến mở bán", open_count, 3, PRIMARY, SELECTED),
                  ("Đơn hiệu lực", confirmed, 4, "#6649AD", "#F0EBFF"),
                  ("Yêu cầu chờ", len(self.pending), 5, WARNING, "#FFF0D7"))
        panels = []
        for label, number, glyph, ink, tint in values:
            panel = ttk.Frame(strip, style="Card.TFrame", padding=(13, 9))
            icon = ttk.Label(panel, style="Surface.TLabel")
            icon.image = navigation_icon(glyph, ink, 36, tint)
            icon.configure(image=icon.image)
            icon.pack(side="right", padx=(5, 0))
            info = surface(panel)
            info.pack(side="left", fill="x", expand=True)
            ttk.Label(info, text=label, style="Surface.TLabel", font=(BODY_FONT, 9),
                      foreground=MUTED).pack(anchor="w")
            ttk.Label(info, text=str(number), style="Surface.TLabel", foreground=TEXT,
                      font=(BODY_FONT, 19, "bold")).pack(anchor="w")
            panels.append(panel)

        def layout(event):
            columns = 4 if event.width >= 4 * (max(p.winfo_reqwidth() for p in panels) + 12) else 2
            for i, panel in enumerate(panels):
                strip.columnconfigure(i, weight=int(i < columns), uniform="metric" if i < columns else "")
                row, col = divmod(i, columns)
                panel.grid(row=row, column=col, sticky="nsew",
                           padx=(0 if not col else 5, 0 if col == columns - 1 else 5), pady=(7 if row else 0, 0))

        strip.bind("<Configure>", layout)

    def schedule(self, parent, upcoming):
        section(parent, "Sắp khởi hành", "Lịch tháng", lambda: self.app.guard(
            lambda: self.app.show("Đợt khởi hành").departure_calendar()))
        self.cover(parent, upcoming[0] if upcoming else None)
        if not upcoming:
            line(parent, "Chưa có đợt khởi hành sắp tới", bold=True, size=12)
            if self.admin:
                guide = ("Chọn tour, đặt ngày đi và số chỗ rồi mở bán để nhận khách." if self.tours else
                         "Hoàn tất lịch trình và bảng giá của tour trước khi tạo đợt đầu tiên.")
            else:
                guide = "Xem trước chương trình và giá tour. Lịch công bố chỉ dùng để tham khảo."
            line(parent, guide, color=MUTED)
            actions = surface(parent)
            actions.pack(fill="x", pady=(10, 0))
            if self.admin and self.tours:
                button(actions, "Tạo đợt khởi hành", self.create_trip, True)
            else:
                button(actions, "Xem danh mục Tour", lambda: self.app.show("Quản lý Tour"), True)
            button(actions, "Tra lịch công bố", lambda: self.app.guard(
                lambda: self.app.show("Đợt khởi hành").published_schedule()))
            return
        for index, dep in enumerate(upcoming[:4]):
            if index:
                rule(parent)
            row = surface(parent)
            row.pack(fill="x")
            if index:
                picture(row, dep)
            info = surface(row)
            info.pack(fill="x", expand=True)
            when = datetime.fromisoformat(dep["starts_at"])
            stamp = f"{when:%d/%m/%Y  ·  %H:%M}     " if index else ""
            line(info, f"{stamp}{dep['code']}   ·   {dep['destination']}", color=PRIMARY, bold=True, size=9)
            line(info, dep["tour_name"], bold=True, size=11 if index else 13)
            line(info, f"{departure_summary(dep)}   ·   {money(dep['price'])}", color=MUTED)
            if not index:
                meter = tk.Canvas(info, autostyle=False, height=6, highlightthickness=0, bg="#E3EDF4")
                meter.pack(fill="x", pady=(9, 8))
                ratio = 1 - dep["remaining"] / max(1, dep["capacity"])
                filled = meter.create_rectangle(0, 0, 0, 6, outline="", fill=WARNING if dep["capacity_warning"] else PRIMARY)
                meter.bind("<Configure>", lambda e: meter.coords(filled, 0, 0, round(e.width * ratio), 6))
            actions = surface(info)
            actions.pack(fill="x")
            if dep["bookable"]:
                button(actions, "Nhận khách", lambda code=dep["code"]: self.app.show_booking(code), primary=not index)
            button(actions, "Xem chuyến", lambda code=dep["code"]: self.app.open_trip(code))
        if len(upcoming) > 4:
            ttk.Button(parent, text="Xem tất cả chuyến", style="Quiet.TButton",
                       command=lambda: self.app.show("Đợt khởi hành")).pack(anchor="w", pady=(8, 0))

    @staticmethod
    def cover(parent, dep):
        cover = tk.Canvas(parent, autostyle=False, bg=SURFACE, height=160, highlightthickness=0)
        cover.pack(fill="x", pady=(0, 12))
        photo = cover.create_image(0, 0, anchor="nw")
        if dep:
            when = datetime.fromisoformat(dep["starts_at"])
            stamp = ttk.Label(cover, style="Surface.TLabel", foreground=TEXT, padding=(12, 6),
                              text=f"{when:%d/%m/%Y}   ·   {when:%H:%M}", font=(BODY_FONT, 10, "bold"))
            cover.create_window(12, 12, window=stamp, anchor="nw")

        def resize(event):
            image = travel_photo(cover, dep or "hero", (event.width, event.height), radius=10)
            cover.itemconfigure(photo, image=image)

        cover.bind("<Configure>", resize)

    def tasks(self, parent):
        box = ttk.Frame(parent, style="Card.TFrame", padding=(15, 14))
        box.pack(fill="x")
        section(box, "Cần xử lý" if self.admin else "Theo dõi yêu cầu", "Làm mới",
                lambda: self.app.guard(self.app.refresh))
        count = sum(bool(b["cancel_request"]) for b in self.pending)
        for kind, label, total in (("Chờ duyệt", "Hủy đơn", count),
                                   ("Giảm khách", "Giảm khách", len(self.pending) - count)):
            row = surface(box)
            row.pack(fill="x", pady=2)
            status_badge(row, str(total), "warning" if total else "neutral").pack(side="left")
            ttk.Button(row, text="Danh sách  ›", style="Quiet.TButton",
                       command=lambda k=kind: self.app.open_requests(k)).pack(side="right")
            ttk.Label(row, text=label, style="Surface.TLabel").pack(side="left", padx=6)
        for order in self.pending[:3]:
            reducing = bool(order.get("reduction_request"))
            kind = "Giảm khách" if reducing else "Chờ duyệt"
            action = ("Xử lý" if self.admin else "Theo dõi") + (" giảm" if reducing else "")
            self.order_line(box, order, action, lambda k=kind, code=order["code"]: self.app.open_requests(k, code))
        if not self.pending:
            line(box, "Không có yêu cầu chờ duyệt.", color=MUTED, size=9)
        if not self.trips:
            return
        for title, rows, empty in (("Cảnh báo số chỗ", self.warnings, "Chưa có chuyến sắp đầy hoặc hết chỗ."),
                                   ("Đơn cần chuẩn bị", self.preparing, "Chưa có đơn cần chuẩn bị.")):
            rule(box)
            line(box, f"{title}   ·   {len(rows)}", bold=True, size=11)
            if not rows:
                line(box, empty, color=MUTED, size=9)
            elif rows is self.warnings:
                for dep in rows[:3]:
                    line(box, f"{dep['tour_name']}  ·  {dep['capacity_label']}  ·  Còn {dep['remaining']} chỗ",
                         color=WARNING)
                    ttk.Button(box, text=f"Xem cảnh báo {dep['code']}", style="Quiet.TButton",
                               command=lambda code=dep["code"]: self.app.open_trip(code)).pack(anchor="w")
            else:
                for order in rows[:3]:
                    self.order_line(box, order, "Xem đơn", lambda code=order["code"]:
                                    self.app.open_record("Đơn đăng ký", code))
            if len(rows) > 3:
                route = "Đợt khởi hành" if rows is self.warnings else "Đơn đăng ký"
                ttk.Button(box, text="Xem tất cả", command=lambda r=route: self.app.show(r)).pack(anchor="w")

    def order_line(self, parent, order, action, callback):
        row = surface(parent)
        row.pack(fill="x", pady=(9, 0))
        ttk.Button(row, text=action, command=callback).pack(side="right", padx=(6, 0))
        info = surface(row)
        info.pack(side="left", fill="x", expand=True)
        line(info, f"{order['contact']['name']} · {order['code']}", bold=True)
        dep = self.trips.get(order["departure_code"])
        if dep:
            when = datetime.fromisoformat(dep["starts_at"])
            line(info, f"{when:%d/%m %H:%M}  ·  {dep['tour_name']}", color=MUTED, size=9)

    def suggestions(self, parent):
        box = ttk.Frame(parent, style="Card.TFrame", padding=(15, 14))
        box.pack(fill="x", pady=(12, 0))
        section(box, "Tour hoạt động", "Tất cả", lambda: self.app.show("Quản lý Tour"))
        by_place = {tour["destination"]: tour for tour in reversed(self.tours)}
        for tour in list(reversed(by_place.values()))[:3]:
            row = surface(box)
            row.pack(fill="x", pady=5)
            picture(row, tour)
            ttk.Button(row, text="Mở", style="Quiet.TButton", command=lambda code=tour["code"]:
                       self.app.open_record("Quản lý Tour", code)).pack(side="right")
            info = surface(row)
            info.pack(side="left", fill="x", expand=True)
            line(info, tour["name"], bold=True, size=9)
            line(info, f"{tour['code']}  ·  {tour['days']} ngày", color=MUTED, size=9)
