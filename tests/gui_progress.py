"""Chạy các màn hình Tk thật với thư mục dữ liệu tạm. python -m tests.gui_progress."""

import argparse
import csv
import json
import sys
from datetime import date, timedelta
from pathlib import Path
import tempfile
import tkinter as tk
from tkinter import messagebox
from unittest.mock import patch

from auth import Session
from demo import load_demo
from gui.app import TourApp
from main import enable_windows_dpi
from service import TourService
from storage import JsonStore


def enter(widget, value):
    widget.delete(0, "end")
    widget.insert(0, value)


def exercise(directory, screenshots=None):
    load_demo(directory)
    session = Session(directory / "accounts.json")
    service = TourService(JsonStore(directory / "tours.json"), session)
    root = tk.Tk()
    errors = []
    root.report_callback_exception = lambda kind, error, tb: errors.append(str(error))

    def capture(name, window):
        if screenshots:
            from PIL import ImageGrab

            window.deiconify()
            window.lift()
            window.event_generate("<Motion>", warp=True, x=25, y=18)
            window.attributes("-topmost", True)
            window.update()
            window.after(350, window.quit)
            window.mainloop()
            image = None
            if sys.platform == "win32":
                # Capture the Tk client, even if another desktop window overlaps it.
                image = ImageGrab.grab(window=window.winfo_id())
            if image is None or image.convert("L").getextrema()[0] == image.convert("L").getextrema()[1]:
                x, y = window.winfo_rootx(), window.winfo_rooty()
                image = ImageGrab.grab(bbox=(x, y, x + window.winfo_width(), y + window.winfo_height()))
            if image.convert("L").getextrema() == (0, 0):
                raise RuntimeError(f"Không chụp được cửa sổ {name}.")
            image.save(screenshots / ("upgrade_" + name + ".png"))
            window.attributes("-topmost", False)

    def save(dialog):
        dialog.save_button.invoke()
        root.update()
        assert not dialog.winfo_exists(), dialog.error.cget("text")

    def login(name, password):
        enter(app.login_username, name)
        enter(app.login_password, password)
        app.login_button.invoke()
        root.update()
        assert app.current == "Tổng quan"

    try:
        app = TourApp(root, service, session)
        login("DieuHanh", "demo-kiemthu")
        for name, nav in app.nav_buttons.items():
            nav.invoke()
            root.update()
            assert app.current == name and not errors, (name, errors)
        original_geometry = root.geometry()
        for size in ("1024x700", "940x600"):
            root.geometry(size)
            root.update()
            for name in app.nav_buttons:
                app.show(name)
                root.update()
                table = getattr(app.page, "table", None)
                if table is not None:
                    assert table.tree.winfo_height() >= 70, (size, name)
                # Even at minimum height, the bottom of the content remains reachable.
                app.viewport.yview_moveto(1)
                root.update_idletasks()
                assert app.viewport.yview()[1] >= 0.99, (size, name)
        root.geometry(original_geometry)
        root.update()
        assert not errors, errors
        app.show("Tài khoản")
        user_form = app.page.create()
        inputs = [
            child
            for row in user_form.body.winfo_children()
            for child in row.winfo_children()
            if child.winfo_class() == "TEntry"
        ]
        enter(inputs[0], "NhanVien")
        enter(inputs[1], "demo-nhanvien")
        save(user_form)
        capture("tai_khoan", root)
        app.show("Quản lý Tour")
        capture("tour", root)
        draft = app.page.edit(False)
        for key, value in dict(code="TEST", name="Tour thực hành", destination="Huế", days="1").items():
            enter(draft.entries[key], value)
        band = draft.bands.edit()
        enter(band.entries["price"], "150000")
        band.entries["is_adult"].invoke()
        save(band)
        save(draft)
        app.show("Lịch trình")
        app.page.tour.set("TEST · Tour thực hành")
        app.page.load()
        app.page.add_day()
        activity = app.page.activity(False)
        enter(activity.entries["place"], "Nhà vườn")
        enter(activity.entries["description"], "Tham quan")
        save(activity)
        assert (
            service.store.read()["tours"]["TEST"]["itinerary"][0]["activities"][0]["place"] == "Nhà vườn"
        )
        app.show("Quản lý Tour")
        app.page.table.tree.selection_set("TEST")
        app.page.toggle()
        app.show("Đợt khởi hành")
        dep = app.page.create()
        enter(dep.entries["code"], "DTEST")
        dep.entries["tour"].set("TEST · Tour thực hành")
        dep.entries["tour"].event_generate("<<ComboboxSelected>>")
        picker = dep.entries["day"]
        picker.drop_down()
        root.update()
        assert picker._top_cal.winfo_viewable(), "Lịch chọn ngày chưa hiển thị"
        picker.drop_down()
        root.update()
        dep.entries["day"].set_date(date.today() + timedelta(days=12))
        save(dep)
        app.page.table.tree.selection_set("DTEST")
        app.page.toggle()
        assert service.store.read()["departures"]["DTEST"]["status"] == "open"
        app.show("Lịch trình")
        app.page.tour.set("T-HUE · Hai ngày khám phá Huế")
        app.page.load()
        capture("lich_trinh", root)
        app.show("Tổng quan")
        capture("tong_quan", root)
        app.logout()
        login("NhanVien", "demo-nhanvien")
        assert "Thống kê" not in app.nav_buttons
        app.show("Đợt khởi hành")
        app.page.table.tree.selection_set("HUE01")
        capture("khoi_hanh", root)
        booking = app.page.book()
        for key, value in dict(
            code="GUI01", name="Khách mẫu", email="demo@example.com", phone="0900000000"
        ).items():
            enter(booking.entries[key], value)
        passenger = booking.passenger_table.edit()
        enter(passenger.entries["name"], "Khách A")
        passenger.entries["birth_date"].set_date(date(1990, 1, 1))
        save(passenger)
        for choice in booking.selected_services.values():
            choice.invoke()
        assert booking.quote()["total"] == 1040000
        booking.canvas.yview_moveto(1)
        capture("bao_gia", booking)
        enter(booking.entries["phone"], "123")
        booking.save_button.invoke()
        root.update()
        assert booking.winfo_exists() and "điện thoại" in booking.error.cget("text").lower()
        assert "GUI01" not in service.store.read()["bookings"]
        enter(booking.entries["phone"], "0900000000")
        save(booking)
        assert service.search(day="", destination="Huế")[0]["remaining"] == 11
        app.show("Đơn đăng ký")
        app.page.table.tree.selection_set("GUI01")
        capture("don_dang_ky", root)
        req = app.page.request()
        enter(req.reason, "Thay đổi kế hoạch")
        save(req)
        app.logout()
        login("DieuHanh", "demo-kiemthu")
        app.show("Thống kê")
        assert sum(row["revenue"] for row in app.page.rows) == 1040000
        capture("thong_ke", root)
        for kind in ("csv", "json"):
            target = directory / ("bao_cao." + kind)
            with (
                patch("gui.reports.filedialog.asksaveasfilename", return_value=str(target)),
                patch.object(messagebox, "showinfo"),
            ):
                app.page.export(kind)
            if kind == "csv":
                with target.open(encoding="utf-8-sig", newline="") as handle:
                    exported = list(csv.DictReader(handle))
            else:
                exported = json.loads(target.read_text(encoding="utf-8"))
            assert sum(int(row["revenue"]) for row in exported) == 1040000
            assert any(row["code"] == "HUE01" for row in exported)
        app.show("Yêu cầu hủy")
        app.page.table.tree.selection_set("GUI01")
        capture("yeu_cau_huy", root)
        decision = app.page.resolve(True)
        enter(decision.reason, "Đã xác minh")
        save(decision)
        assert service.store.read()["bookings"]["GUI01"]["status"] == "cancelled"
        assert next(d for d in service.search() if d["code"] == "HUE01")["remaining"] == 12
        assert not errors, errors
    finally:
        root.destroy()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Kiểm tra màn hình Tkinter bằng dữ liệu mẫu tạm.")
    parser.add_argument("--screenshots", type=Path, help="Lưu ảnh cửa sổ thật (cần Pillow).")
    args = parser.parse_args()
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
    enable_windows_dpi()
    with (
        tempfile.TemporaryDirectory() as folder,
        patch.object(messagebox, "askyesno", return_value=True),
        patch.object(messagebox, "showerror", side_effect=AssertionError),
    ):
        exercise(Path(folder), args.screenshots)
    print(
        "PASS - 8 admin screens, resizable content at 1024x700 and 940x600, calendar popup, invalid phone rejected, staff access, tour, itinerary, departure, preview 1040000, booking, pending revenue, CSV and JSON export, approved cancellation, 12 seats."
    )
