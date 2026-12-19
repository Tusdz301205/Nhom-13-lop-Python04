"""Cửa sổ chính, xác thực và điều hướng."""

import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
import ttkbootstrap as bootstrap
from gui.design import (
    install_theme, PRIMARY, SECONDARY, NAV_ACTIVE, NAV_OVER, SURFACE, SIDEBAR_TEXT, DISPLAY_FONT, BORDER,
)
from gui.widgets import BG, MUTED, NAVY, error_text, navigation_icon, reveal_focus
from gui.finder import Finder
from gui.overview import Overview
from gui.catalog import ItineraryView, TourView
from gui.departures import DepartureView
from gui.bookings import BookingView, CancellationView
from gui.reports import ReportView
from gui.accounts import AccountView
from gui.booking_wizard import BookingWizard
from gui.login import login_button, login_feedback, login_field, login_surface

BOOKING = "Tìm chuyến và đăng ký Tour"


class MainWindow:
    """Cửa sổ, đăng nhập, tổng quan và điều hướng theo vai trò."""

    def __init__(self, root, service, session):
        self.root, self.service, self.session = root, service, session
        self.page = None
        root.title("TourDesk   ·   Quản lý Tour và Lịch trình Du lịch   |   Nhóm 13")
        root.geometry(
            f"{min(1280, root.winfo_screenwidth() - 40)}x{min(820, root.winfo_screenheight() - 95)}"
        )
        root.minsize(940, 600)
        root.configure(bg=BG)
        root.protocol("WM_DELETE_WINDOW", self.close)
        bootstrap.Style(theme="litera")
        self.style = install_theme(root)
        root.configure(bg=BG)
        self.icons = [navigation_icon(index, SIDEBAR_TEXT) for index in range(9)]
        self.brand_icon = navigation_icon(10, size=32)
        self.search_icon = navigation_icon(9, MUTED, 17)
        self.arrow_icon = navigation_icon(12, MUTED, 17)
        self.logout_icon = navigation_icon(11, SIDEBAR_TEXT, 17)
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
        self.previous = []
        self.finder = None
        self.page = None
        setup = self.session.needs_setup()
        body = login_surface(self.root, setup)
        self.login_username, _ = login_field(body, "Tên đăng nhập")
        password_label = "Mật khẩu · tối thiểu 8 ký tự" if setup else "Mật khẩu"
        self.login_password, self.login_show_password = login_field(body, password_label, password=True)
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

        self.login_button = login_button(body, title, login)
        self.login_error = login_feedback(body)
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
        mark = tk.Label(brand, autostyle=False, image=self.brand_icon, bg=NAVY, bd=0, padx=0, pady=0)
        mark.pack(side="left", padx=(0, 6))
        brand_title = tk.Label(brand, autostyle=False, text="TourDesk", fg=SURFACE, bg=NAVY,
                               font=(DISPLAY_FONT, 14, "bold"), anchor="w")
        brand_title.pack(side="left")
        footer = tk.Frame(sidebar, autostyle=False, bg=NAVY)
        footer.pack(side="bottom", fill="x", padx=14, pady=8)
        tk.Frame(footer, autostyle=False, bg=NAV_OVER, height=1).pack(fill="x", pady=(0, 6))
        account = tk.Label(footer, autostyle=False, fg=SURFACE, bg=NAVY,
                           anchor="w", font=("Segoe UI", 10, "bold"))
        account.pack(fill="x")
        footer_role = tk.Label(footer, autostyle=False, text=self.role_name, fg=SIDEBAR_TEXT,
                               bg=NAVY, anchor="w", font=("Segoe UI", 9))
        footer_role.pack(fill="x")
        signout = tk.Button(footer, autostyle=False, text="Đăng xuất", image=self.logout_icon,
                            compound="left", anchor="w", command=self.logout, bd=0, font=("Segoe UI", 9),
                            highlightthickness=1, highlightbackground=NAVY, highlightcolor=SECONDARY,
                            fg=SIDEBAR_TEXT, bg=NAVY, activebackground=NAV_OVER, activeforeground=SURFACE,
                            cursor="hand2", padx=5, pady=4)
        signout.pack(fill="x", pady=(4, 0))
        signout.bind("<Return>", lambda e: signout.invoke())
        nav = tk.Canvas(sidebar, autostyle=False, bg=NAVY, highlightthickness=0)
        nav.pack(fill="both", expand=True)
        nav_body = tk.Frame(nav, autostyle=False, bg=NAVY)
        item = nav.create_window(0, 0, anchor="nw", window=nav_body)
        nav_body.bind("<Configure>", lambda e: nav.configure(scrollregion=nav.bbox("all")))
        nav.bind("<Configure>", lambda e: nav.itemconfigure(item, width=e.width))
        groups = {
            "Tiếp nhận & đơn": [("Tổng quan", "Tổng quan", 0), (BOOKING, "Đăng ký tour", 8),
                               ("Đơn đăng ký", "Đơn đăng ký", 4), ("Yêu cầu hủy", "Hủy / giảm khách", 5)],
            "Điều hành tour": [("Quản lý Tour", "Danh sách tour", 1), ("Lịch trình", "Lịch trình", 2),
                              ("Đợt khởi hành", "Đợt khởi hành", 3)],
        }
        if self.session.role == "Admin":
            groups["Quản trị"] = [("Thống kê", "Thống kê", 6), ("Tài khoản", "Tài khoản", 7)]
        else:
            groups["Cá nhân"] = [("Tài khoản", "Tài khoản", 7)]
        self.nav_buttons, self.locations = {}, {}
        group_labels = []
        for group, entries in groups.items():
            heading = tk.Label(nav_body, autostyle=False, text=group.upper(), fg="#99B6CB",
                               bg=NAVY, font=("Segoe UI", 9, "bold"), anchor="w")
            heading.pack(fill="x", padx=18, pady=(9, 2))
            group_labels.append((group, heading))
            for name, label, icon in entries:
                self.locations[name] = (group, label)
                link = tk.Button(nav_body, autostyle=False, text=label, image=self.icons[icon],
                                 compound="left", anchor="w", borderwidth=0, bg=NAVY, fg="white",
                                 activebackground=NAV_OVER, activeforeground="white",
                                 font=("Segoe UI", 10), padx=7, pady=4, cursor="hand2",
                                 highlightthickness=1, highlightcolor=SECONDARY, highlightbackground=NAVY,
                                 command=lambda n=name: self.open_navigation(n))
                link.pack(fill="x", padx=9, pady=1)
                self.nav_buttons[name] = link
                link.bind("<Return>", lambda e: e.widget.invoke())
        workspace = ttk.Frame(self.root)
        workspace.pack(side="left", fill="both", expand=True)
        top = tk.Frame(workspace, autostyle=False, bg="white")
        top.pack(fill="x")
        self.back_link = ttk.Button(top, image=self.arrow_icon, text=" Trở lại", compound="left",
                                    style="Quiet.TButton", command=self.go_back)
        self.back_link.pack(side="left", padx=(12, 6), pady=9)
        self.crumb = tk.Label(top, autostyle=False, bg=SURFACE, fg=MUTED, anchor="w", font=("Segoe UI", 10))
        self.quick_button = ttk.Button(top, text="  Tìm nhanh     Ctrl + K", image=self.search_icon,
                                       style="Bar.TButton", compound="left", command=self.open_finder)
        self.quick_button.pack(side="right", padx=(4, 18), pady=8)
        self.find_button = ttk.Button(top, text="Tìm kiếm", style="Quiet.TButton", command=self.focus_search)
        self.crumb.pack(side="left", fill="x", expand=True)
        tk.Frame(workspace, autostyle=False, bg=BORDER, height=1).pack(fill="x")
        self.root.bind("<Control-k>", self.open_finder)
        self.root.bind("<Control-f>", lambda event: self.focus_search())
        self.root.bind("<Alt-Left>", lambda event: self.go_back())

        self.viewport = tk.Canvas(workspace, autostyle=False, bg=BG, highlightthickness=0)
        scroll = ttk.Scrollbar(workspace, orient="vertical", command=self.viewport.yview)
        scroll.pack(side="right", fill="y")
        self.viewport.pack(fill="both", expand=True)
        self.viewport.configure(yscrollcommand=scroll.set)
        self.root.bind("<FocusIn>", lambda event: reveal_focus(self.viewport, event))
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
                username = self.session.username
                account.configure(text=username)
                while len(username) > 1 and account.winfo_reqwidth() > width - 28:
                    username = username[:-1]
                    account.configure(text=username + "…")
                self.back_link.configure(text="" if width < 220 else " Trở lại")
                self.crumb.configure(text=self.crumb_text(width))
                brand.pack_configure(pady=(4, 2) if compact else (20, 12))
                if compact:
                    footer_role.pack_forget()
                elif not footer_role.winfo_manager():
                    footer_role.pack(before=signout, fill="x")
                footer.pack_configure(pady=3 if compact else 8)
                # Ở DPI cao, ưu tiên giữ đầy đủ chữ trước biểu tượng trang trí.
                brand_title.configure(font=(DISPLAY_FONT, 14, "bold"))
                if brand_title.winfo_reqwidth() + 36 > width - 24:
                    mark.pack_forget()
                    if brand_title.winfo_reqwidth() > width - 24:
                        brand_title.configure(font=(DISPLAY_FONT, 12, "bold"))
                elif not mark.winfo_manager():
                    mark.pack(before=brand_title, side="left", padx=(0, 6))
                for name, link in self.nav_buttons.items():
                    text = self.locations[name][1]
                    if width == 168 and name == "Quản lý Tour":
                        text = "Tour"
                    if width < 220 and name == "Yêu cầu hủy":
                        text = "Hủy / giảm"
                    link.configure(text=text, font=("Segoe UI", 9 if width == 168 else 10),
                                   padx=4 if width == 168 else 7, pady=1 if compact else 6)
                    link.pack_configure(padx=6 if width == 168 else 9, pady=0 if compact else 1)
                for group, label in group_labels:
                    pad = 8 if width == 168 else 14
                    label.configure(text=group.upper())
                    if label.winfo_reqwidth() > width - 2 * pad:
                        short = {"Tiếp nhận & đơn": "TIẾP NHẬN", "Điều hành tour": "ĐIỀU HÀNH"}
                        label.configure(text=short.get(group, group.upper()))
                    label.pack_configure(padx=pad, pady=(4 if compact else 14, 1))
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
            elif event.widget is self.viewport or (
                path.startswith(str(self.viewport)) and event.widget.winfo_class() not in
                ("Treeview", "Listbox", "TCombobox", "Text", "Canvas")
            ):
                self.viewport.yview_scroll(-int(event.delta / 120), "units")

        self.root.bind("<MouseWheel>", wheel)
        self.show("Tổng quan")

    def crumb_text(self, width):
        if not self.current:
            return ""
        group, label = self.locations[self.current]
        return label if width < 220 else f"{group}    /    {label}"

    def open_finder(self, event=None):
        if self.session.role and self.root.grab_current() is None:
            self.finder = self.guard(lambda: Finder(self))
        return "break"

    def search_entry(self):
        if isinstance(self.page, BookingWizard) and (self.page.saved or self.page.step != 0):
            return None
        if isinstance(self.page, DepartureView):
            return self.page.filters["destination"]
        entry = getattr(self.page, "query", None)
        return entry if hasattr(entry, "selection_range") and entry.winfo_exists() else None

    def update_search_control(self):
        if self.search_entry() is None:
            self.find_button.pack_forget()
        else:
            label = "Tra cứu chuyến" if isinstance(self.page, DepartureView) else "Tìm trong trang"
            self.find_button.configure(text=label)
            self.find_button.pack(before=self.crumb, side="right", padx=(0, 6))

    def focus_search(self):
        entry = self.search_entry()
        if entry is None:
            return "break"
        page = self.page
        if isinstance(page, BookingWizard):
            page.expand_search()
        if isinstance(page, DepartureView):
            page.focus_filters()
            self.viewport.yview_moveto(0)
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
            self.root.unbind("<Control-k>")
            self.root.unbind("<Alt-Left>")
            self.root.unbind("<FocusIn>")
            self.login_screen()

    def open_navigation(self, name):
        if name != self.current:
            return self.guard(lambda: self.show(name))


    def go_back(self):
        if self.previous:
            self.show(self.previous[-1][0], returning=True)
        return "break"

    def show_booking(self, departure_code=None):
        return self.show(BOOKING, departure_code=departure_code)

    def open_trip_search(self):
        """Mở bộ lọc hiện có, không đặt lại giá trị hay bỏ bản nháp."""
        page = self.page if isinstance(self.page, DepartureView) else self.show("Đợt khởi hành")
        if page is not None:
            self.focus_search()


    def show(self, name, returning=False, departure_code=None):
        if name not in self.nav_buttons or not self.may_leave():
            return None
        state, scroll = None, 0
        if returning:
            _, state, scroll = self.previous.pop()
        elif self.current and self.current != name:
            capture = getattr(self.page, "navigation_state", None)
            self.previous.append((self.current, capture() if capture else None, self.viewport.yview()[0]))
            self.previous = self.previous[-30:]
        self.current = name
        self.viewport.yview_moveto(0)
        for key, widget in self.nav_buttons.items():
            widget.configure(bg=NAV_ACTIVE if key == name else NAVY, fg=SURFACE if key == name else SIDEBAR_TEXT)
        self.crumb.configure(text=self.crumb_text(self.sidebar.winfo_width()))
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
            if state is not None:
                self.page.restore_navigation(state)
        self.update_search_control()
        self._resize_content()
        if returning and scroll:
            page = self.page

            def restore_offset():
                if self.current == name and self.page is page and self.viewport.winfo_exists():
                    self._resize_content()
                    self.viewport.yview_moveto(scroll)

            self.root.after_idle(restore_offset)
        return self.page

    def refresh(self):
        refresh_page = getattr(self.page, "refresh", None)
        if refresh_page:
            refresh_page()
        elif self.session.role and self.current == "Tổng quan":
            self.show("Tổng quan")

    def dashboard(self):
        Overview(self.content, self).pack(fill="both", expand=True)

    def open_record(self, route, code):
        """Dùng chung kiểm tra bản nháp và đối chiếu mã khi mở kết quả."""
        if route == "Đợt khởi hành":
            self.open_trip(code)
            return
        page = self.show(route)
        if page is None:
            return
        if code not in page.records:
            self.toast(f"Mã {code} không còn trong danh sách.")
        elif route == "Quản lý Tour":
            page.select_tour(code)
        else:
            page.select_booking(code)

    def open_trip(self, code):
        page = self.show("Đợt khởi hành")
        if page is not None and code in page.records:
            page.open_departure(code)
        elif page is not None:
            self.toast(f"Đợt {code} không còn trong danh sách.")

    def open_requests(self, kind, code=None):
        page = self.show("Yêu cầu hủy")
        if page is None:
            return
        if page.status_filter.get() != kind:
            page.status_filter.set(kind)
            page.refresh()
        if code is not None:
            if code in page.records:
                page.select_booking(code)
            else:
                self.toast(f"Yêu cầu của đơn {code} đã thay đổi. Hãy kiểm tra lại danh sách.")


TourApp = MainWindow
