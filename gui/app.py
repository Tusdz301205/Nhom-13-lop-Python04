"""Cửa sổ chính, xác thực và điều hướng."""

import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
import ttkbootstrap as bootstrap
from PIL import Image, ImageTk
from gui.travel_images import travel_photo
from datetime import datetime
from gui.design import install_theme, PRIMARY, SECONDARY, SELECTED, HOVER, SURFACE, BORDER, SIDEBAR_TEXT, DANGER, DISPLAY_FONT, status_badge
from gui.widgets import (
    BG,
    BLUE,
    INK,
    MUTED,
    NAVY,
    STATUS,
    button,
    wrapped_label,
    cards,
    error_text,
    field,
    header,
    navigation_icon,
)
from gui.catalog import ItineraryView, TourView
from gui.departures import DepartureView
from gui.bookings import BookingView, CancellationView
from gui.reports import ReportView
from gui.accounts import AccountView
from gui.booking_wizard import BookingWizard

BOOKING = "Tìm chuyến và đăng ký Tour"


class MainWindow:
    """Cửa sổ, đăng nhập, tổng quan và điều hướng theo vai trò."""

    def __init__(self, root, service, session):
        self.root, self.service, self.session = root, service, session
        self.page = None
        root.title("Nhóm 13 · Quản lý Tour và Lịch trình Du lịch")
        root.geometry(
            f"{min(1280, root.winfo_screenwidth() - 40)}x{min(820, root.winfo_screenheight() - 95)}"
        )
        root.minsize(940, 600)
        root.configure(bg=BG)
        root.protocol("WM_DELETE_WINDOW", self.close)
        bootstrap.Style(theme="litera")
        self.style = install_theme(root)
        root.configure(bg=BG)
        self.icons = [navigation_icon(index, SIDEBAR_TEXT) for index in range(8)]
        self.login_screen()

    def guard(self, action):
        try:
            return action()
        except (ValueError, TypeError, KeyError, AttributeError, OSError) as exc:
            messagebox.showerror("Kiểm tra thông tin", error_text(exc), parent=self.root)

    def clear(self):
        for child in self.root.winfo_children():
            child.destroy()

    def close(self):
        if self.may_leave() and messagebox.askyesno("Đóng ứng dụng", "Kết thúc phiên làm việc?", parent=self.root):
            self.root.destroy()

    def login_screen(self):
        self.clear()
        self.page = None
        setup = self.session.needs_setup()
        hero = tk.Canvas(self.root, autostyle=False, bg=PRIMARY, highlightthickness=0)
        hero.place(relwidth=.52, relheight=1)
        pending = [None]

        def paint():
            pending[0] = None
            width, height = hero.winfo_width(), hero.winfo_height()
            if min(width, height) < 20:
                return
            hero.delete("all")
            photo = travel_photo(hero, "hero", (width, height))
            hero.create_image(0, 0, anchor="nw", image=photo)
            # A translucent full-image gradient protects the headline on a bright sky or water.
            tint = Image.new("RGBA", (1, height))
            r, g, b = (int(PRIMARY[i:i+2], 16) for i in (1, 3, 5))
            tint.putdata([(r, g, b, int(20+218*(y/max(1,height-1))**1.8)) for y in range(height)])
            hero.tint = ImageTk.PhotoImage(tint.resize((width, height)), master=hero)
            hero.create_image(0, 0, anchor="nw", image=hero.tint)
            x = max(24, width // 13)
            hero.create_text(x, height-154, anchor="sw", text="Quản lý tour\nvà lịch trình", fill=SURFACE,
                             font=(DISPLAY_FONT, 27 if width < 540 else 35, "bold"), width=width-2*x)
            hero.create_text(x, height-118, anchor="sw", text="Không gian làm việc của đội điều hành du lịch.",
                             fill=SURFACE, font=("Segoe UI", 11), width=width-2*x)
            hero.create_text(x, height-35, anchor="sw", text="Vịnh Hạ Long, Việt Nam", fill=SIDEBAR_TEXT,
                             font=("Segoe UI", 10))

        def resize(event):
            if pending[0] is not None:
                hero.after_cancel(pending[0])
            pending[0] = hero.after(45, paint)
        hero.bind("<Configure>", resize)
        hero.bind("<Destroy>", lambda e: hero.after_cancel(pending[0]) if pending[0] is not None else None)
        body = ttk.Frame(self.root, padding=(14, 12))
        body.place(relx=.76, rely=.5, relwidth=.41, anchor="center")
        ttk.Label(body, text="ĐIỀU HÀNH TOUR", foreground=PRIMARY,
                  font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 12))
        login_heading = ttk.Label(body, text="Thiết lập quản trị" if setup else "Chào mừng trở lại",
                  style="Title.TLabel", wraplength=465)
        login_heading.pack(anchor="w")
        body.bind("<Configure>", lambda event: login_heading.configure(wraplength=max(150, event.width-32)))
        wrapped_label(body, "Tạo tài khoản quản trị để bắt đầu." if setup else "Đăng nhập bằng tài khoản nội bộ của bạn.",
                      style="Muted.TLabel")
        self.login_username = field(body, "Tên đăng nhập")
        self.login_password = field(body, "Mật khẩu · tối thiểu 8 ký tự" if setup else "Mật khẩu", kind="password")
        visible = tk.BooleanVar(master=body)
        self.login_show_password = ttk.Checkbutton(body, text="Hiện mật khẩu", variable=visible,
                command=lambda: self.login_password.configure(show="" if visible.get() else "*"))
        self.login_show_password.pack(anchor="w", pady=4)
        error_space = ttk.Frame(body, height=body.winfo_fpixels("24p"))
        error_space.pack(fill="x")
        error_space.pack_propagate(False)
        self.login_error = ttk.Label(error_space, foreground=DANGER, wraplength=300)
        self.login_error.pack(anchor="w")
        title = "Tạo Admin và bắt đầu" if setup else "Đăng nhập"

        def authenticate():
            try:
                if setup and self.session.needs_setup():
                    self.session.setup_admin(self.login_username.get(), self.login_password.get())
                self.session.login(self.login_username.get(), self.login_password.get())
                self.home()
            except (ValueError, OSError) as exc:
                self.login_error.configure(text=error_text(exc))
                self.login_button.configure(text=title, state="normal")
                self.login_password.focus_set()

        def login():
            if self.login_button.instate(["disabled"]):
                return
            self.login_error.configure(text="")
            if not self.login_username.get().strip() or not self.login_password.get():
                missing = self.login_password if self.login_username.get().strip() else self.login_username
                self.login_error.configure(text="Nhập mật khẩu." if missing is self.login_password else "Nhập tên đăng nhập.")
                missing.focus_set()
                return
            self.login_button.configure(text="Đang xác thực…", state="disabled")
            body.after_idle(authenticate)

        self.login_button = ttk.Button(body, text=title, style="Primary.TButton", command=login)
        self.login_button.pack(fill="x", pady=(4, 0))
        for entry in (self.login_username, self.login_password):
            entry.bind("<Return>", lambda event: self.login_button.invoke())
        self.login_username.focus_set()

    def toast(self, text):
        self.last_toast = text
        old = getattr(self, "_toast", None)
        if old is not None and old.winfo_exists():
            old.destroy()
        label = tk.Label(self.root, autostyle=False, text=text, bg=PRIMARY, fg=SURFACE,
                         padx=18, pady=10, font=("Segoe UI", 10), wraplength=380)
        label.place(relx=1, rely=1, x=-24, y=-18, anchor="se")
        label.lift()
        self._toast = label
        self.root.after(3200, lambda: label.destroy() if label.winfo_exists() else None)

    def home(self):
        self.clear()
        self.current = None
        self.page = None
        self.previous = []
        self.role_name = "Quản trị viên" if self.session.role == "Admin" else "Nhân viên"
        self.sidebar = sidebar = tk.Frame(self.root, autostyle=False, bg=NAVY, width=228)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        brand = tk.Frame(sidebar, autostyle=False, bg=NAVY)
        brand.pack(fill="x", padx=12, pady=(20, 12))
        mark = tk.Canvas(brand, autostyle=False, width=30, height=32, bg=NAVY, highlightthickness=0)
        mark.pack(side="left", padx=(0, 6))
        mark.create_oval(2, 3, 28, 29, outline=SIDEBAR_TEXT, width=1)
        mark.create_polygon(21, 7, 17, 19, 9, 24, 13, 13, fill=SIDEBAR_TEXT)
        tk.Label(brand, autostyle=False, text="Điều hành", fg=SURFACE, bg=NAVY,
                 font=(DISPLAY_FONT, 14, "bold"), anchor="w").pack(side="left")
        footer = tk.Frame(sidebar, autostyle=False, bg=NAVY)
        footer.pack(side="bottom", fill="x", padx=14, pady=8)
        tk.Label(footer, autostyle=False, text=self.session.username, fg="white", bg=NAVY,
                 anchor="w", font=("Segoe UI", 10, "bold")).pack(fill="x")
        tk.Label(footer, autostyle=False, text=self.role_name, fg=SIDEBAR_TEXT, bg=NAVY, anchor="w").pack(fill="x")
        ttk.Button(footer, text="Đăng xuất", command=self.logout).pack(fill="x", pady=(4, 0))
        nav = tk.Canvas(sidebar, autostyle=False, bg=NAVY, highlightthickness=0)
        nav.pack(fill="both", expand=True)
        nav_body = tk.Frame(nav, autostyle=False, bg=NAVY)
        item = nav.create_window(0, 0, anchor="nw", window=nav_body)
        nav_body.bind("<Configure>", lambda e: nav.configure(scrollregion=nav.bbox("all")))
        nav.bind("<Configure>", lambda e: nav.itemconfigure(item, width=e.width))
        groups = {
            "Công việc": [("Tổng quan", "Tổng quan", 0), (BOOKING, "Đăng ký tour", 4),
                          ("Đơn đăng ký", "Đơn đăng ký", 4)],
            "Quản lý tour": [("Quản lý Tour", "Danh sách tour", 1), ("Lịch trình", "Lịch trình", 2),
                             ("Đợt khởi hành", "Đợt khởi hành", 3)],
            "Xử lý": [("Yêu cầu hủy", "Yêu cầu hủy", 5)],
            "Quản trị": [("Thống kê", "Thống kê", 6), ("Tài khoản", "Tài khoản", 7)],
        }
        self.nav_buttons, self.locations = {}, {}
        group_labels = []
        for group, entries in groups.items():
            heading = tk.Label(nav_body, autostyle=False, text=group.upper(), fg=SIDEBAR_TEXT,
                               bg=NAVY, font=("Segoe UI", 9, "bold"), anchor="w")
            heading.pack(fill="x", padx=18, pady=(9, 2))
            group_labels.append(heading)
            for name, label, icon in entries:
                if name == "Thống kê" and self.session.role != "Admin":
                    continue
                self.locations[name] = (group, label)
                link = tk.Button(nav_body, autostyle=False, text=label, image=self.icons[icon],
                                 compound="left", anchor="w", borderwidth=0, bg=NAVY, fg="white",
                                 activebackground=HOVER, activeforeground="white",
                                 font=("Segoe UI", 10), padx=7, pady=4, cursor="hand2",
                                 highlightthickness=1, highlightcolor=SECONDARY, highlightbackground=NAVY,
                                 command=lambda n=name: self.guard(lambda: self.show(n)))
                link.pack(fill="x", padx=9, pady=1)
                self.nav_buttons[name] = link
        workspace = ttk.Frame(self.root)
        workspace.pack(side="left", fill="both", expand=True)
        top = tk.Frame(workspace, autostyle=False, bg="white")
        top.pack(fill="x")
        self.back_link = ttk.Button(top, text="‹  Trở lại", command=self.go_back)
        self.back_link.pack(side="left", padx=(16, 8), pady=10)
        self.crumb = tk.Label(top, autostyle=False, bg="white", fg=MUTED, font=("Segoe UI", 10))
        self.crumb.pack(side="left")
        status_badge(top, self.role_name, "success").pack(side="right", padx=12)
        self.find_button = ttk.Button(top, text="Tìm kiếm", command=self.focus_search)
        self.root.bind("<Control-f>", lambda event: self.focus_search())

        self.viewport = tk.Canvas(workspace, autostyle=False, bg=BG, highlightthickness=0)
        scroll = ttk.Scrollbar(workspace, orient="vertical", command=self.viewport.yview)
        scroll.pack(side="right", fill="y")
        self.viewport.pack(fill="both", expand=True)
        self.viewport.configure(yscrollcommand=scroll.set)
        self.content = ttk.Frame(self.viewport, padding=(18, 12))
        content_item = self.viewport.create_window(0, 0, anchor="nw", window=self.content)

        last_size = [None]

        def resize(event=None):
            root_width = self.root.winfo_width()
            width = 168 if root_width < 1010 else 194 if root_width < 1150 else 228
            compact = self.root.winfo_height() < 700
            if last_size[0] != (width, compact):
                last_size[0] = (width, compact)
                sidebar.configure(width=width)
                for name, link in self.nav_buttons.items():
                    text = self.locations[name][1]
                    if width == 168 and name == "Quản lý Tour":
                        text = "Tour"
                    link.configure(text=text, font=("Segoe UI", 9 if width == 168 else 10),
                                   padx=4 if width == 168 else 7, pady=1 if compact else 4)
                    link.pack_configure(padx=6 if width == 168 else 9)
                for label in group_labels:
                    label.pack_configure(pady=(4 if compact else 9, 1))
            self.viewport.itemconfigure(content_item, width=self.viewport.winfo_width())
            self.viewport.configure(scrollregion=self.viewport.bbox("all"))

        def reveal_link(event):
            offset = event.widget.winfo_y()
            end = offset + event.widget.winfo_height()
            top = nav.canvasy(0)
            if offset < top or end > top + nav.winfo_height():
                target = offset if offset < top else end - nav.winfo_height()
                nav.yview_moveto(target / max(1, nav_body.winfo_height()))

        for link in self.nav_buttons.values():
            link.bind("<FocusIn>", reveal_link)
        self.viewport.bind("<Configure>", resize)
        self.content.bind("<Configure>", resize)
        self._resize_content = resize

        def wheel(event):
            if event.widget.winfo_toplevel() != self.root:
                return
            path = str(event.widget)
            if path.startswith(str(nav)):
                nav.yview_scroll(-int(event.delta / 120), "units")
            elif path.startswith(str(self.viewport)) and event.widget.winfo_class() not in (
                "Treeview", "Listbox", "TCombobox", "Text", "Canvas"
            ):
                self.viewport.yview_scroll(-int(event.delta / 120), "units")

        self.root.bind("<MouseWheel>", wheel)
        self.show("Tổng quan")

    def search_entry(self):
        if isinstance(self.page, BookingWizard) and (self.page.saved or self.page.step != 0):
            return None
        entry = getattr(self.page, "query", None)
        return entry if hasattr(entry, "selection_range") and entry.winfo_exists() else None

    def update_search_control(self):
        if self.search_entry() is None:
            self.find_button.pack_forget()
        else:
            self.find_button.pack(side="right", padx=(0, 6))

    def focus_search(self):
        entry = self.search_entry()
        if entry is None:
            return "break"
        page = self.page
        if getattr(page, "compact", False) and not entry.winfo_ismapped():
            if isinstance(page, TourView) and page.detail_open and page.editor is None:
                page.toggle_panel()
            elif isinstance(page, (BookingView, CancellationView)) and page.detail_mode:
                page.show_order_list()
        def focus_entry():
            if entry.winfo_exists() and entry.winfo_ismapped():
                entry.focus_set()
                entry.selection_range(0, "end")
        self.root.after_idle(focus_entry)
        return "break"

    def may_leave(self):
        check = getattr(self.page, "can_leave", None)
        return check is None or check()

    def logout(self):
        if self.may_leave():
            self.session.logout()
            self.root.unbind("<MouseWheel>")
            self.root.unbind("<Control-f>")
            self.login_screen()

    def go_back(self):
        if self.previous:
            self.show(self.previous[-1], returning=True)

    def show_booking(self, departure_code=None):
        return self.show(BOOKING, departure_code=departure_code)

    def show(self, name, returning=False, departure_code=None):
        if name not in self.nav_buttons or not self.may_leave():
            return None
        if returning:
            self.previous.pop()
        elif self.current and self.current != name:
            self.previous.append(self.current)
        self.current = name
        self.viewport.yview_moveto(0)
        for key, widget in self.nav_buttons.items():
            widget.configure(bg=HOVER if key == name else NAVY)
        self.crumb.configure(text="   /   ".join(self.locations[name]))
        self.back_link.configure(state="normal" if self.previous else "disabled")
        for child in self.content.winfo_children():
            child.destroy()
        self.page = None
        if name == "Tổng quan":
            self.dashboard()
        else:
            views = {"Quản lý Tour": TourView, "Lịch trình": ItineraryView, "Đợt khởi hành": DepartureView,
                     "Đơn đăng ký": BookingView, "Yêu cầu hủy": CancellationView,
                     "Thống kê": ReportView, "Tài khoản": AccountView}
            if name == BOOKING:
                self.page = BookingWizard(self.content, self, departure_code=departure_code)
            else:
                self.page = views[name](self.content, self)
            self.page.pack(fill="both", expand=True)
        self.update_search_control()
        self._resize_content()
        return self.page

    def refresh(self):
        refresh_page = getattr(self.page, "refresh", None)
        if refresh_page:
            refresh_page()
        elif self.session.role and self.current == "Tổng quan":
            self.show("Tổng quan")

    def dashboard(self):
        admin = self.session.role == "Admin"
        now = self.service.now()
        departures = self.service.search()
        upcoming = [d for d in departures
                    if d["status"] != "cancelled" and datetime.fromisoformat(d["starts_at"]) > now]
        trips = {d["code"]: d for d in departures}
        orders = self.service.list_bookings()
        pending = sorted((b for b in orders if b["cancel_request"]),
                         key=lambda b: trips[b["departure_code"]]["starts_at"])
        future_codes = {d["code"] for d in upcoming}
        preparing = [b for b in orders if b["status"] == "confirmed" and not b["cancel_request"]
                     and b["departure_code"] in future_codes]
        preparing.sort(key=lambda b: trips[b["departure_code"]]["starts_at"])
        bar = header(self.content, f"Xin chào, {self.session.username}", f"{self.role_name}  ·  {now:%d/%m/%Y}")
        ttk.Button(bar, text="Đăng ký Tour", style="Primary.TButton", command=self.show_booking).pack(side="left")
        ttk.Button(bar, text="Tìm tour", command=lambda: self.show("Quản lý Tour")).pack(side="left", padx=6)
        if admin:
            actions = ttk.Menubutton(bar, text="Thao tác nhanh")
            menu = tk.Menu(actions, tearoff=False)
            menu.add_command(label="Tạo tour", command=lambda: self.guard(lambda: self.show("Quản lý Tour").edit(False)))
            menu.add_command(label="Tạo đợt khởi hành", command=lambda: self.guard(lambda: self.show("Đợt khởi hành").create()))
            menu.add_command(label="Xem báo cáo", command=lambda: self.show("Thống kê"))
            actions.configure(menu=menu)
            actions.pack(side="right")

        cards(self.content, [
            ("Tour hoạt động", sum(t["active"] for t in self.service.list_tours()), "Trong danh mục", 1),
            ("Đợt mở bán", sum(d["status"] == "open" for d in upcoming), "Chưa khởi hành", 3),
            ("Đơn hiệu lực", sum(b["status"] == "confirmed" for b in orders), "Đã xác nhận", 4),
            ("Yêu cầu hủy", len(pending), "Chờ xử lý", 5),
        ])
        board = ttk.Frame(self.content)
        board.pack(fill="x", pady=(0, 12))
        for column in (0, 1):
            board.columnconfigure(column, weight=1, uniform="desk")
        attention = ttk.Frame(board, padding=16, style="Card.TFrame")
        schedule = ttk.Frame(board, padding=16, style="Card.TFrame")
        attention.grid(row=0, column=0, sticky="nsew", padx=(0, 4))
        schedule.grid(row=0, column=1, sticky="nsew", padx=(4, 0))
        last_layout = [None]
        def arrange_board(event):
            stacked = event.width < 770
            if stacked == last_layout[0]:
                return
            last_layout[0] = stacked
            board.columnconfigure(1, weight=0 if stacked else 1, uniform="" if stacked else "desk")
            attention.grid_configure(padx=(0, 0 if stacked else 4))
            schedule.grid_configure(row=int(stacked), column=int(not stacked),
                                    padx=(0 if stacked else 4, 0), pady=(8 if stacked else 0, 0))
        board.bind("<Configure>", arrange_board)
        wrapped_label(attention, "Công việc cần xử lý", style="SurfaceTitle.TLabel")
        for title, group, is_request in (("Yêu cầu hủy chờ duyệt", pending, True), ("Đơn cần chuẩn bị", preparing, False)):
            status_badge(attention, f"{title}  ·  {len(group)}", "warning" if group and is_request else "neutral").pack(anchor="w", pady=4)
            for booking in group[:3]:
                dep = trips[booking["departure_code"]]
                when = datetime.fromisoformat(dep["starts_at"])
                wrapped_label(attention, f"{booking['contact']['name']} · {booking['code']}\n{dep['tour_name']} · {when:%d/%m %H:%M}")

                def open_work(code=booking["code"], request=is_request):
                    page = self.show("Yêu cầu hủy" if request else "Đơn đăng ký")
                    page.select_booking(code)
                ttk.Button(attention, text=("Xử lý" if admin else "Theo dõi") if is_request else "Xem đơn",
                           command=open_work).pack(anchor="w")
            if not group:
                wrapped_label(attention, "Chưa có yêu cầu chờ duyệt." if is_request else "Chưa có đơn cần chuẩn bị.", foreground=MUTED)
            if len(group) > 3:
                ttk.Button(attention, text="Xem tất cả", command=lambda flag=is_request: self.show("Yêu cầu hủy" if flag else "Đơn đăng ký")).pack(anchor="w")
            ttk.Separator(attention).pack(fill="x", pady=8)
        wrapped_label(schedule, "Chuyến sắp khởi hành", style="SurfaceTitle.TLabel")
        for dep in upcoming[:4]:
            when = datetime.fromisoformat(dep["starts_at"])
            row = ttk.Frame(schedule, style="Surface.TFrame")
            row.pack(fill="x", pady=5)
            photo = travel_photo(row, dep, (64, 52), radius=8)
            ttk.Label(row, image=photo, style="Surface.TLabel").pack(side="left", padx=(0, 8))
            info = ttk.Frame(row, style="Surface.TFrame")
            info.pack(side="left", fill="x", expand=True)
            wrapped_label(info, f"{when:%d/%m · %H:%M}    {STATUS[dep['status']]}", foreground=BLUE)
            wrapped_label(info, dep["tour_name"], font=("Segoe UI", 10, "bold"))
            wrapped_label(schedule, f"Còn {dep['remaining']} / {dep['capacity']} chỗ", foreground=MUTED)
            ttk.Button(schedule, text="Xem chuyến", command=lambda code=dep["code"]: self.show("Đợt khởi hành").open_departure(code)).pack(anchor="w")
            ttk.Separator(schedule).pack(fill="x", pady=6)
        if not upcoming:
            wrapped_label(schedule, "Chưa có đợt sắp đi trong lịch vận hành.", foreground=MUTED)
            ttk.Button(schedule, text="Tra lịch công bố", command=lambda: self.guard(lambda: self.show("Đợt khởi hành").published_schedule())).pack(anchor="w")


TourApp = MainWindow
