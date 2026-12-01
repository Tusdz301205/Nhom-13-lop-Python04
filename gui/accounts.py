"""Tài khoản nội bộ và đổi mật khẩu."""

from tkinter import ttk
from gui.widgets import DataTable, Dialog, button, field, header


class AccountView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        bar = header(self, "Tài khoản", "Quản lý tài khoản đăng nhập nội bộ và mật khẩu.")
        button(bar, "Đổi mật khẩu", self.password, True)
        if app.session.role == "Admin":
            button(bar, "Tạo nhân viên", self.create)
        self.table = DataTable(self, [("username", "Tên đăng nhập"), ("role", "Vai trò")])
        self.table.pack(fill="both", expand=True)
        self.refresh()

    def refresh(self):
        records = (
            self.app.session.list_users()
            if self.app.session.role == "Admin"
            else [{"username": self.app.session.username, "role": self.app.session.role}]
        )
        self.table.fill(
            (r["username"], (r["username"], "Quản trị viên" if r["role"] == "Admin" else "Nhân viên"))
            for r in records
        )

    def create(self):
        dialog = Dialog(self.app, "Tạo tài khoản nhân viên")
        user = field(dialog.body, "Tên đăng nhập")
        password = field(dialog.body, "Mật khẩu · tối thiểu 8 ký tự", kind="password")
        dialog.commit(lambda: self.app.session.create_user(user.get(), password.get()))
        return dialog

    def password(self):
        dialog = Dialog(self.app, "Đổi mật khẩu")
        old = field(dialog.body, "Mật khẩu hiện tại", kind="password")
        new = field(dialog.body, "Mật khẩu mới · tối thiểu 8 ký tự", kind="password")
        confirm = field(dialog.body, "Nhập lại mật khẩu mới", kind="password")

        def save():
            if new.get() != confirm.get():
                raise ValueError("Mật khẩu nhập lại chưa trùng khớp.")
            self.app.session.change_password(old.get(), new.get())

        dialog.commit(save)
        return dialog
