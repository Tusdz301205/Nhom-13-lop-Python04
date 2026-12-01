"""Cửa sổ chính, xác thực và điều hướng."""

import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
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
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(".", font=("Segoe UI", 10), background=BG, foreground=INK)
        style.configure("TFrame", background=BG)
        style.configure("TLabel", background=BG)
        style.configure("Title.TLabel", font=("Segoe UI", 23, "bold"), foreground=NAVY)
        style.configure("Muted.TLabel", foreground=MUTED)
        style.configure("TButton", padding=(12, 8), background="white", borderwidth=1)
        style.map("TButton", background=[("active", "#E6EDF7")])
        style.configure("Primary.TButton", background=BLUE, foreground="white", borderwidth=0)
        style.map("Primary.TButton", background=[("active", "#194FA3")])
        style.configure("TEntry", padding=7, fieldbackground="white")
        style.configure("TCombobox", padding=6)
        style.configure(
            "Treeview", background="white", fieldbackground="white", rowheight=36, borderwidth=0
        )
        style.configure(
            "Treeview.Heading", background="#E7EDF5", font=("Segoe UI", 10, "bold"), padding=10
        )
        style.map("Treeview", background=[("selected", "#D8E7FC")], foreground=[("selected", INK)])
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
        panel = tk.Frame(self.root, bg=NAVY)
        panel.place(relx=0, rely=0, relwidth=0.43, relheight=1)
        tk.Label(
            panel, text="NHÓM 13 / PYTHON04", bg=NAVY, fg="#AAC7EB", font=("Segoe UI", 12, "bold")
        ).place(relx=0.12, rely=0.18)
        tk.Label(
            panel,
            text="Quản lý tour và\nlịch trình du lịch",
            justify="left",
            bg=NAVY,
            fg="white",
            font=("Segoe UI", 26, "bold"),
        ).place(relx=0.12, rely=0.33)
        tk.Label(
            panel,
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
        sidebar = tk.Frame(self.root, bg=NAVY, width=210)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        tk.Label(
            sidebar, text="NHÓM 13", bg=NAVY, fg="white", font=("Segoe UI", 20, "bold"), anchor="w"
        ).pack(fill="x", padx=24, pady=(30, 4))
        tk.Label(
            sidebar, text="ĐIỀU HÀNH TOUR", bg=NAVY, fg="#AAC7EB", font=("Segoe UI", 9), anchor="w"
        ).pack(fill="x", padx=24, pady=(0, 16))
        self.nav_buttons = {}
        for name in (
            "Tổng quan",
            "Quản lý Tour",
            "Lịch trình",
            "Đợt khởi hành",
            "Đơn đăng ký",
            "Yêu cầu hủy",
            "Thống kê",
            "Tài khoản",
        ):
            if name == "Thống kê" and self.session.role != "Admin":
                continue
            nav = tk.Button(
                sidebar,
                text=name,
                command=lambda n=name: self.guard(lambda: self.show(n)),
                anchor="w",
                relief="flat",
                bg=NAVY,
                fg="#D6E3F4",
                activebackground="#24496F",
                activeforeground="white",
                font=("Segoe UI", 11),
                cursor="hand2",
                padx=20,
                pady=6,
            )
            nav.pack(fill="x", padx=10, pady=2)
            self.nav_buttons[name] = nav
        tk.Label(
            sidebar,
            text=f"{self.session.username}\n{self.session.role}",
            justify="left",
            anchor="w",
            bg=NAVY,
            fg="#AAC7EB",
        ).pack(side="bottom", fill="x", padx=24, pady=18)
        ttk.Button(sidebar, text="Đăng xuất", command=self.logout).pack(
            side="bottom", fill="x", padx=20, pady=8
        )
        self.content = ttk.Frame(self.root, padding=24)
        self.content.pack(side="left", fill="both", expand=True)
        self.show("Tổng quan")

    def logout(self):
        self.session.logout()
        self.login_screen()

    def show(self, name):
        self.current = name
        for key, widget in self.nav_buttons.items():
            widget.configure(bg="#24496F" if key == name else NAVY)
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
            text="Giá trị đơn và báo cáo doanh thu thể hiện số dự kiến.",
            style="Muted.TLabel",
        ).pack(anchor="w", pady=(12, 0))


TourApp = MainWindow
