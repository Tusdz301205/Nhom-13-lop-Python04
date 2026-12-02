"""Cửa sổ chính, xác thực và điều hướng."""

import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
import ttkbootstrap as bootstrap
from datetime import datetime
from gui.widgets import (
    BG,
    BLUE,
    DataTable,
    INK,
    MUTED,
    NAVY,
    STATUS,
    button,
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
        style = bootstrap.Style(theme="litera")
        self.style = style
        self.icons = [navigation_icon(index) for index in range(8)]
        style.configure(".", font=("Segoe UI", 10), background=BG, foreground=INK)
        style.configure("TFrame", background=BG)
        style.configure("TLabel", background=BG)
        style.configure("Title.TLabel", font=("Segoe UI", 23, "bold"), foreground=NAVY)
        style.configure("Muted.TLabel", foreground=MUTED)
        style.configure(
            "TButton",
            foreground=INK,
            padding=(14, 9),
            background="white",
            borderwidth=1,
            bordercolor="#CBD9DF",
            lightcolor="#CBD9DF",
            darkcolor="#CBD9DF",
        )
        style.map(
            "TButton",
            background=[("active", "#E7F1F2"), ("!active", "white")],
            foreground=[("disabled", "#8A9AA4"), ("!disabled", INK)],
            bordercolor=[("focus", BLUE), ("!focus", "#CBD9DF")],
        )
        style.configure("Primary.TButton", background=BLUE, foreground="white", borderwidth=0)
        style.map(
            "Primary.TButton",
            background=[("active", "#06636D"), ("!active", BLUE)],
            foreground=[("!disabled", "white")],
            bordercolor=[("!disabled", BLUE)],
        )
        style.configure("Danger.TButton", foreground="#B42338", background="white", padding=(14, 9))
        style.map("Danger.TButton", foreground=[("!disabled", "#B42338")])
        style.configure("TEntry", padding=7, fieldbackground="white")
        style.configure("TCombobox", padding=6)
        style.configure(
            "Treeview", background="white", fieldbackground="white", rowheight=42, borderwidth=0
        )
        style.configure(
            "Treeview.Heading", background="#E9F0F4", font=("Segoe UI", 10, "bold"), padding=10
        )
        style.map("Treeview", background=[("selected", "#D9EEF0")], foreground=[("selected", INK)])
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
        if messagebox.askyesno("Đóng ứng dụng", "Kết thúc phiên làm việc?", parent=self.root):
            self.root.destroy()

    def login_screen(self):
        self.clear()
        self.page = None
        setup = self.session.needs_setup()
        panel = tk.Frame(self.root, autostyle=False, bg=NAVY)
        panel.place(relx=0, rely=0, relwidth=0.43, relheight=1)
        tk.Label(
            panel,
            autostyle=False,
            text="NHÓM 13 / PYTHON04",
            bg=NAVY,
            fg="#AAC7EB",
            font=("Segoe UI", 12, "bold"),
        ).place(relx=0.12, rely=0.18)
        tk.Label(
            panel,
            autostyle=False,
            text="Quản lý tour và\nlịch trình du lịch",
            justify="left",
            bg=NAVY,
            fg="white",
            font=("Segoe UI", 26, "bold"),
        ).place(relx=0.12, rely=0.33)
        tk.Label(
            panel,
            autostyle=False,
            text="Ứng dụng điều hành nội bộ",
            justify="left",
            bg=NAVY,
            fg="#AAC7EB",
            font=("Segoe UI", 11),
        ).place(relx=0.12, rely=0.68)
        body = ttk.Frame(self.root, padding=30)
        body.place(relx=0.71, rely=0.5, anchor="center", relwidth=0.43)
        ttk.Label(
            body, text="Thiết lập quản trị" if setup else "Chào mừng trở lại", style="Title.TLabel"
        ).pack(anchor="w")
        ttk.Label(
            body,
            text="Tạo tài khoản đầu tiên để bắt đầu."
            if setup
            else "Đăng nhập tài khoản nội bộ của bạn.",
            style="Muted.TLabel",
        ).pack(anchor="w", pady=(8, 22))
        self.login_username = field(body, "Tên đăng nhập")
        self.login_password = field(body, "Mật khẩu · tối thiểu 8 ký tự", kind="password")
        self.login_error = ttk.Label(body, foreground="#B42318", wraplength=350)
        self.login_error.pack(anchor="w", pady=12)

        def login():
            try:
                if setup and self.session.needs_setup():
                    self.session.setup_admin(self.login_username.get(), self.login_password.get())
                self.session.login(self.login_username.get(), self.login_password.get())
                self.home()
            except (ValueError, OSError) as exc:
                self.login_error.configure(text=error_text(exc))

        self.login_button = ttk.Button(
            body,
            text="Tạo Admin và bắt đầu" if setup else "Đăng nhập",
            style="Primary.TButton",
            command=login,
        )
        self.login_button.pack(fill="x", pady=6)
        self.login_password.bind("<Return>", lambda event: self.login_button.invoke())
        self.login_username.focus_set()

    def home(self):
        self.clear()
        sidebar = tk.Frame(self.root, autostyle=False, bg=NAVY, width=224)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        tk.Label(
            sidebar,
            autostyle=False,
            text="NHÓM 13",
            bg=NAVY,
            fg="white",
            font=("Segoe UI", 19, "bold"),
            anchor="w",
        ).pack(fill="x", padx=24, pady=(18, 4))
        tk.Label(
            sidebar,
            autostyle=False,
            text="ĐIỀU HÀNH TOUR",
            bg=NAVY,
            fg="#AAC7EB",
            font=("Segoe UI", 9),
            anchor="w",
        ).pack(fill="x", padx=24, pady=(0, 16))
        tk.Label(
            sidebar,
            autostyle=False,
            text=f"{self.session.username}\n{'Quản trị viên' if self.session.role == 'Admin' else 'Nhân viên'}",
            justify="left",
            anchor="w",
            bg=NAVY,
            fg="#AAC7EB",
        ).pack(side="bottom", fill="x", padx=24, pady=8)
        ttk.Button(sidebar, text="Đăng xuất", command=self.logout).pack(
            side="bottom", fill="x", padx=20, pady=8
        )
        nav_canvas = tk.Canvas(sidebar, autostyle=False, bg=NAVY, highlightthickness=0)
        nav_canvas.pack(fill="both", expand=True)
        nav_body = tk.Frame(nav_canvas, autostyle=False, bg=NAVY)
        nav_item = nav_canvas.create_window(0, 0, anchor="nw", window=nav_body)
        nav_body.bind(
            "<Configure>", lambda event: nav_canvas.configure(scrollregion=nav_canvas.bbox("all"))
        )
        nav_canvas.bind(
            "<Configure>", lambda event: nav_canvas.itemconfigure(nav_item, width=event.width)
        )
        nav_body.bind(
            "<MouseWheel>", lambda event: nav_canvas.yview_scroll(-int(event.delta / 120), "units")
        )
        self.nav_buttons = {}
        for index, name in enumerate(
            (
                "Tổng quan",
                "Quản lý Tour",
                "Lịch trình",
                "Đợt khởi hành",
                "Đơn đăng ký",
                "Yêu cầu hủy",
                "Thống kê",
                "Tài khoản",
            )
        ):
            if name == "Thống kê" and self.session.role != "Admin":
                continue
            nav = tk.Button(
                nav_body,
                autostyle=False,
                text=name,
                image=self.icons[index],
                compound="left",
                command=lambda n=name: self.guard(lambda: self.show(n)),
                anchor="w",
                relief="flat",
                bg=NAVY,
                fg="#D6E3F4",
                activebackground="#24496F",
                activeforeground="white",
                font=("Segoe UI", 11),
                cursor="hand2",
                padx=12,
                pady=5,
            )
            nav.pack(fill="x", padx=10, pady=2)
            nav.bind(
                "<MouseWheel>", lambda event: nav_canvas.yview_scroll(-int(event.delta / 120), "units")
            )
            self.nav_buttons[name] = nav
        workspace = ttk.Frame(self.root)
        workspace.pack(side="left", fill="both", expand=True)
        top = tk.Frame(workspace, autostyle=False, bg="white", height=48)
        top.pack(fill="x")
        tk.Label(
            top,
            autostyle=False,
            text="ĐIỀU HÀNH DU LỊCH",
            bg="white",
            fg=MUTED,
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left", padx=24, pady=14)
        tk.Label(
            top, autostyle=False, text=datetime.now().strftime("%d/%m/%Y"), bg="white", fg=MUTED
        ).pack(side="right", padx=24)
        viewport = tk.Canvas(workspace, autostyle=False, bg=BG, highlightthickness=0)
        scroll = ttk.Scrollbar(workspace, orient="vertical", command=viewport.yview)
        scroll.pack(side="right", fill="y")
        viewport.pack(fill="both", expand=True)
        viewport.configure(yscrollcommand=scroll.set)
        self.content = ttk.Frame(viewport, padding=(24, 18))
        item = viewport.create_window(0, 0, anchor="nw", window=self.content)

        def resize_content(event):
            viewport.itemconfigure(item, width=event.width, height=max(700, event.height))
            viewport.configure(scrollregion=viewport.bbox("all"))

        viewport.bind("<Configure>", resize_content)
        self.content.bind(
            "<Configure>", lambda event: viewport.configure(scrollregion=viewport.bbox("all"))
        )
        self.viewport = viewport
        self.show("Tổng quan")

    def logout(self):
        self.session.logout()
        self.login_screen()

    def show(self, name):
        self.current = name
        self.viewport.yview_moveto(0)
        for key, widget in self.nav_buttons.items():
            widget.configure(bg="#205361" if key == name else NAVY)
        for child in self.content.winfo_children():
            child.destroy()
        self.page = None
        if name == "Tổng quan":
            self.dashboard()
        else:
            views = {
                "Quản lý Tour": TourView,
                "Lịch trình": ItineraryView,
                "Đợt khởi hành": DepartureView,
                "Đơn đăng ký": BookingView,
                "Yêu cầu hủy": CancellationView,
                "Thống kê": ReportView,
                "Tài khoản": AccountView,
            }
            self.page = views[name](self.content, self)
            self.page.pack(fill="both", expand=True)

    def refresh(self):
        if self.page:
            self.page.refresh()
        elif self.session.role:
            self.show("Tổng quan")

    def dashboard(self):
        header(self.content, "Tổng quan", "Theo dõi lịch khởi hành và các công việc cần xử lý.")
        tours = self.service.list_tours()
        departures = self.service.search()
        bookings = self.service.list_bookings()
        cards(
            self.content,
            [
                ("Tour hoạt động", sum(t["active"] for t in tours)),
                ("Đợt mở bán", sum(d["status"] == "open" for d in departures)),
                ("Yêu cầu chờ duyệt", sum(bool(b["cancel_request"]) for b in bookings)),
            ],
        )
        bar = ttk.Frame(self.content)
        bar.pack(fill="x", pady=(0, 12))
        button(bar, "Tìm đợt và đăng ký khách", lambda: self.show("Đợt khởi hành"), True)
        if self.session.role == "Admin":
            button(bar, "Xem báo cáo dự kiến", lambda: self.show("Thống kê"))
        ttk.Label(self.content, text="Các đợt khởi hành", font=("Segoe UI", 14, "bold")).pack(
            anchor="w", pady=12
        )
        table = DataTable(
            self.content,
            [
                ("code", "Mã đợt"),
                ("tour", "Tour"),
                ("date", "Khởi hành"),
                ("remaining", "Chỗ còn"),
                ("status", "Trạng thái"),
            ],
        )
        table.pack(fill="both", expand=True)
        table.fill(
            (
                d["code"],
                (
                    d["code"],
                    d["tour_name"],
                    d["starts_at"].replace("T", " "),
                    d["remaining"],
                    STATUS[d["status"]],
                ),
            )
            for d in departures
        )
        ttk.Label(
            self.content,
            text="Các khoản trên đơn và báo cáo là giá trị dự kiến.",
            style="Muted.TLabel",
        ).pack(anchor="w", pady=(12, 0))


TourApp = MainWindow
