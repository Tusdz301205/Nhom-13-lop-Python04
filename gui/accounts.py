"""Hồ sơ cá nhân, đổi mật khẩu và quản lý nhân viên theo quyền đăng nhập."""
from tkinter import StringVar, ttk, messagebox
from gui.design import DANGER, MUTED, PRIMARY, SELECTED, status_badge, search_bar
from gui.widgets import DataTable, field, header, wrapped_label, error_text, navigation_icon, button


class AccountView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self.draft = None
        session = app.session
        bar = header(self, "Tài khoản", "Hồ sơ đăng nhập và quyền truy cập của bạn.")
        profile = ttk.Frame(bar, style="Card.TFrame", padding=(20, 12))
        profile.pack(fill="x")
        avatar = ttk.Label(profile, style="Surface.TLabel")
        avatar.image = navigation_icon(7, PRIMARY, 54, SELECTED)
        avatar.configure(image=avatar.image)
        avatar.grid(row=0, column=0, rowspan=2, padx=(0, 14))
        username = ttk.Label(profile, text=session.username, style="SurfaceTitle.TLabel", wraplength=260)
        username.grid(row=0, column=1, sticky="ew")
        username.bind("<Configure>", lambda event: username.configure(wraplength=max(120, event.width)))
        status_badge(profile, "Quản trị viên" if session.role == "Admin" else "Nhân viên", "success").grid(
            row=1, column=1, sticky="w", pady=(4, 0))
        profile.columnconfigure(1, weight=1)
        ttk.Button(profile, text="Đổi mật khẩu", command=self.password).grid(row=0, column=2, rowspan=2, padx=4)
        ttk.Button(profile, text="Đăng xuất", command=app.logout).grid(row=0, column=3, rowspan=2)
        self.editor = ttk.Frame(self)
        self.editor.pack(fill="x")
        if session.role == "Admin":
            workspace = ttk.Frame(self)
            workspace.pack(fill="x")
            users = ttk.Frame(workspace)
            users.grid(row=0, column=0, sticky="new")
            group = ttk.Frame(users)
            group.pack(fill="x", pady=8)
            ttk.Label(group, text="Tài khoản nội bộ", foreground=PRIMARY, font=("Segoe UI", 13, "bold")).pack(side="left")
            ttk.Button(group, text="Tạo nhân viên", command=self.create, style="Primary.TButton").pack(side="right")
            self.query = search_bar(users, "Tìm theo tên đăng nhập hoặc vai trò", self.refresh)
            self.table = DataTable(users, [("username", "Tên đăng nhập"), ("role", "Vai trò")], height=5,
                                   empty_text="Không có tài khoản phù hợp. Xóa từ khóa để xem lại danh sách.")
            self.table.pack(fill="x", pady=8)
            self.refresh()
            policy = app.service.get_cancel_policy()
            box = ttk.Frame(workspace, style="Card.TFrame", padding=16)
            box.grid(row=1, column=0, sticky="new")
            workspace.columnconfigure(0, weight=3, uniform="account")

            def fit(event):
                narrow = event.width < max(925, self.winfo_fpixels("560p"))
                workspace.columnconfigure(1, weight=0 if narrow else 2, uniform="" if narrow else "account")
                box.grid_configure(row=int(narrow), column=int(not narrow),
                                   padx=(0 if narrow else 16, 0), pady=(8, 0))

            workspace.bind("<Configure>", fit)
            wrapped_label(box, "Duyệt hủy toàn đơn", style="SurfaceTitle.TLabel")
            wrapped_label(box, "Số giờ được tính từ lúc gửi yêu cầu đến giờ khởi hành. Thay đổi chỉ áp dụng cho yêu cầu mới.",
                          foreground=MUTED)
            self.auto = field(box, "Tự động duyệt hủy đơn", policy["enabled"], "check")
            self.hours = field(box, "Số giờ tối thiểu", policy["hours"])
            self.policy_status = wrapped_label(box, "")
            self.policy_dirty_note = wrapped_label(box, "", foreground=DANGER)
            self.policy_initial = policy.copy()
            self.policy_hours = StringVar(master=self, value=self.hours.get())
            self.hours.configure(textvariable=self.policy_hours)
            self.policy_hours.trace_add("write", lambda *_: self.update_policy_draft())
            self.auto.configure(command=self.update_policy_draft)
            self.policy_label(policy)
            actions = ttk.Frame(box, style="Surface.TFrame")
            actions.pack(fill="x")
            button(actions, "Lưu chính sách", lambda: app.guard(self.save_policy), True)
            button(actions, "Khôi phục đang áp dụng", self.revert_policy)
        else:
            help_box = ttk.Frame(self, style="Card.TFrame", padding=16)
            help_box.pack(fill="x")
            wrapped_label(help_box, "Công việc của nhân viên", style="SurfaceTitle.TLabel")
            wrapped_label(help_box, "Tra cứu chuyến, đăng ký khách, cập nhật đơn và theo dõi yêu cầu hủy hoặc giảm khách.",
                          foreground=MUTED)
            wrapped_label(help_box, "Dùng Ctrl + K để tìm nhanh hoặc Ctrl + F để tìm trong trang.", foreground=MUTED)

    def policy_changed(self):
        return (hasattr(self, "policy_initial") and
                (self.auto.get(), self.policy_hours.get().strip()) !=
                (self.policy_initial["enabled"], str(self.policy_initial["hours"])))

    def update_policy_draft(self):
        self.policy_dirty_note.configure(text="Có thay đổi chưa lưu. Chính sách đang áp dụng vẫn giữ nguyên."
                                         if self.policy_changed() else "")

    def revert_policy(self):
        self.policy_initial = self.app.service.get_cancel_policy().copy()
        self.auto.value.set(self.policy_initial["enabled"])
        self.policy_hours.set(str(self.policy_initial["hours"]))
        self.policy_label(self.policy_initial)
        self.update_policy_draft()

    def policy_label(self, policy):
        mode = f"Tự động từ {policy['hours']} giờ" if policy["enabled"] else "Duyệt thủ công"
        self.policy_status.configure(text=f"Đang áp dụng · {mode}")

    def save_policy(self):
        value = self.hours.get().strip()
        if not value.isdecimal() or len(value) > 9:
            self.hours.focus_set()
            raise ValueError("Nhập số giờ nguyên không âm, tối đa 9 chữ số.")
        self.app.service.set_cancel_policy(self.auto.get(), int(value))
        self.revert_policy()
        self.app.toast("Đã lưu chính sách cho các yêu cầu mới.")

    def refresh(self):
        if self.app.session.role == "Admin":
            term = self.query.get().casefold().strip()
            rows = []
            for user in self.app.session.list_users():
                name, role = user["username"], user["role"]
                label = "Quản trị viên" if role == "Admin" else "Nhân viên"
                if term in f"{name} {role} {label}".casefold():
                    rows.append((name, (name, label)))
            self.table.fill(rows)

    def can_leave(self):
        form_dirty = self.draft is not None and any(entry.get() for entry in self.draft.entries.values())
        policy_dirty = self.policy_changed()
        if not form_dirty and not policy_dirty:
            return True
        scope = "Biểu mẫu tài khoản và chính sách hủy" if form_dirty and policy_dirty else (
            "Chính sách hủy" if policy_dirty else "Biểu mẫu tài khoản")
        return messagebox.askyesno("Bỏ thay đổi?", f"{scope} có thay đổi chưa lưu. Bỏ thay đổi và rời trang?",
                                   parent=self.app.root, default="no")

    def can_close_form(self):
        if self.draft is None or not any(entry.get() for entry in self.draft.entries.values()):
            return True
        note = " Chính sách hủy đang soạn vẫn được giữ." if self.policy_changed() else ""
        return messagebox.askyesno("Bỏ biểu mẫu?", "Bỏ thông tin tài khoản đang nhập?" + note,
                                   parent=self.app.root, default="no")

    def _close(self):
        if self.draft is not None:
            self.draft.destroy()
            self.draft = None

    def _edit(self, title, specs, action, notice):
        if self.draft is not None:
            if self.draft.title_text == title or not self.can_close_form():
                return self.draft
            self._close()
        panel = self.draft = ttk.Frame(self.editor, style="Card.TFrame", padding=16)
        panel.pack(fill="x", pady=(0, 8))
        panel.title_text = title
        wrapped_label(panel, title, style="SurfaceTitle.TLabel")
        panel.body = ttk.Frame(panel, style="Surface.TFrame")
        panel.body.pack(fill="x")
        panel.entries = {key: field(panel.body, label, kind=kind) for key, label, kind in specs}
        panel.error = ttk.Label(panel, style="Surface.TLabel", foreground=DANGER, wraplength=480)
        panel.error.pack(anchor="w", pady=(6, 0))
        actions = ttk.Frame(panel, style="Surface.TFrame")
        actions.pack(fill="x", pady=(8, 4))

        def save():
            values = {key: entry.get() for key, entry in panel.entries.items()}
            try:
                for key, entry in panel.entries.items():
                    entry.state(["!invalid"])
                    if not values[key].strip():
                        entry.state(["invalid"])
                        entry.focus_set()
                        raise ValueError("Điền đầy đủ các trường trước khi lưu.")
                if "confirm" in values and values["new"] != values["confirm"]:
                    panel.entries["confirm"].state(["invalid"])
                    panel.entries["confirm"].focus_set()
                    raise ValueError("Mật khẩu nhập lại chưa trùng khớp.")
                action(values)
            except (ValueError, OSError) as exc:
                panel.error.configure(text=error_text(exc))
                return
            self._close()
            self.refresh()
            self.app.toast(notice)

        panel.save_button = ttk.Button(actions, text="Lưu thay đổi", style="Primary.TButton", command=save)
        panel.save_button.pack(side="left")
        ttk.Button(actions, text="Hủy nhập", command=lambda: self.can_close_form() and self._close()).pack(side="left", padx=6)
        entries = list(panel.entries.values())
        entries[0].focus_set()

        def next_or_save(event):
            index = entries.index(event.widget)
            if index + 1 < len(entries):
                entries[index + 1].focus_set()
            else:
                panel.save_button.invoke()
            return "break"

        for entry in entries:
            entry.bind("<Return>", next_or_save)
        self.app.viewport.yview_moveto(0)
        return panel

    def create(self):
        self.app.session.require("Admin")
        return self._edit("Tạo tài khoản nhân viên",
                          [("username", "Tên đăng nhập", "text"), ("password", "Mật khẩu · tối thiểu 8 ký tự", "password")],
                          lambda v: self.app.session.create_user(v["username"], v["password"]), "Đã tạo tài khoản nhân viên.")

    def password(self):
        def change(values):
            if values["new"] != values["confirm"]:
                raise ValueError("Mật khẩu nhập lại chưa trùng khớp.")
            self.app.session.change_password(values["old"], values["new"])

        return self._edit("Đổi mật khẩu",
                          [("old", "Mật khẩu hiện tại", "password"), ("new", "Mật khẩu mới · tối thiểu 8 ký tự", "password"),
                           ("confirm", "Nhập lại mật khẩu mới", "password")], change, "Đã cập nhật mật khẩu.")
