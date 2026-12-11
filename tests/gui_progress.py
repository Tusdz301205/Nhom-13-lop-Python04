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
            if image is None:
                x, y = window.winfo_rootx(), window.winfo_rooty()
                image = ImageGrab.grab(bbox=(x, y, x + window.winfo_width(), y + window.winfo_height()))
            if image.convert("L").getextrema() == (0, 0):
                raise RuntimeError(f"Không chụp được cửa sổ {name}.")
            image.save(screenshots / (name + ".png"))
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
        root.maxsize(1920, 1080)
        for size in ("1920x1080", "1280x820", "1024x700", "940x600"):
            root.overrideredirect(size == "1920x1080")
            root.geometry(size + "+0+0")
            root.update()
            print("Tk", size, root.winfo_width(), root.winfo_height(), "DPI", round(root.winfo_fpixels("1i")), flush=True)
            assert size == f"{root.winfo_width()}x{root.winfo_height()}"
            for name in app.nav_buttons:
                app.show(name)
                root.update()
                table = getattr(app.page, "table", None)
                if table is not None and hasattr(table, "tree") and table.tree.winfo_ismapped():
                    assert table.tree.winfo_height() >= 70, (size, name)
                # Even at minimum height, the bottom of the content remains reachable.
                app.viewport.yview_moveto(1)
                root.update_idletasks()
                assert app.viewport.yview()[1] >= 0.99, (size, name)
        root.geometry(original_geometry)
        root.update()
        assert not errors, errors
        app.show("Tài khoản")
        app.page.auto.invoke()
        enter(app.page.hours, "96")
        app.page.save_policy()
        assert service.get_cancel_policy() == {"enabled": True, "hours": 96}
        app.page.auto.invoke()
        app.page.save_policy()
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
        places = app.page.destinations()
        form = places.edit(False)
        for key, value in dict(code="DD", name="Huế", province="Huế").items():
            enter(form.entries[key], value)
        save(form)
        assert places.table.tree.exists("DD")
        capture("diem_den", places)
        places.destroy()
        draft = app.page.edit(False)
        assert "Huế" in draft.entries["destination"].cget("values")
        for key, value in dict(code="TEST", name="Tour thực hành", destination="Huế", days="1").items():
            enter(draft.entries[key], value)
        band = draft.bands.edit()
        enter(band.entries["price"], "150000")
        band.entries["is_adult"].invoke()
        save(band)
        save(draft)
        assert service.store.read()["tours"]["TEST"]["destination_id"] == "DD"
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
        app.page.select_tour("TEST")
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
        app.page.open_departure("DTEST")
        app.page.toggle()
        assert service.store.read()["departures"]["DTEST"]["status"] == "open"
        change = app.page.reschedule()
        enter(change.entries["hour"], "14:30")
        enter(change.entries["reason"], "Đổi giờ đón")
        save(change)
        record = service.store.read()["departures"]["DTEST"]
        assert record["history"][-1]["action"] == "rescheduled"
        log = app.page.history(record)
        capture("lich_su_dot", log)
        log.destroy()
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
        app.page.open_departure("HUE01")
        capture("khoi_hanh", root)
        booking = app.page.book()
        capture("chon_chuyen", root)

        assert booking.step == 0
        for key, value in dict(
            code="GUI01", name="Khách mẫu", email="demo@example.com", phone="0900000000"
        ).items():
            enter(booking.entries[key], value)
        enter(booking.person_name, "Khách A")
        booking.person_birth.set_date(date(1990, 1, 1))
        booking.add_person()
        capture("hanh_khach", root)
        enter(booking.entries["phone"], "123")
        booking.next()
        assert booking.step == 0 and "điện thoại" in booking.error.cget("text")
        enter(booking.entries["phone"], "0900000000")

        assert booking.step == 0
        for choice in booking.selected_services.values():
            choice.invoke()
        capture("dich_vu", root)
        booking.next()
        assert booking.step == 1 and booking.displayed["total"] == 1040000
        assert service.store.read()["bookings"] == {}
        booking.back()
        assert booking.entries["name"].get() == "Khách mẫu" and len(booking.passengers) == 1
        booking.next()
        root.update()
        booking.edit_people_button.invoke()
        assert booking.step == 0 and booking.entries["name"].get() == "Khách mẫu"
        booking.next()

        assert booking.step == 1 and booking.displayed["total"] == 1040000
        capture("bao_gia", root)
        booking.next()
        booking.next()
        assert booking.saved and len(service.store.read()["bookings"]) == 1
        assert service.search(day="", destination="Huế")[0]["remaining"] == 11
        app.show("Đơn đăng ký")
        app.page.select_booking("GUI01")
        capture("don_dang_ky", root)
        root.update()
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
        app.page.select_booking("GUI01")
        capture("yeu_cau_huy", root)
        root.update()
        decision = app.page.resolve(True)
        enter(decision.reason, "Đã xác minh")
        save(decision)
        assert service.store.read()["bookings"]["GUI01"]["status"] == "cancelled"
        assert next(d for d in service.search() if d["code"] == "HUE01")["remaining"] == 12
        app.logout()
        login("NhanVien", "demo-nhanvien")
        app.show("Đợt khởi hành")
        app.page.open_departure("HUE01")
        family = app.page.book()
        for key, value in dict(code="FAMILY", name="Liên hệ", email="family@example.org", phone="0900000001").items():
            enter(family.entries[key], value)
        for index in range(5):
            enter(family.person_name, f"Khách {index}")
            family.person_birth.set_date(date(1990, 1, 1))
            family.add_person()
        family.next()
        assert family.step == 1 and "FAMILY" not in service.store.read()["bookings"]
        family.next()
        assert family.saved, family.error.cget("text")
        app.show("Đơn đăng ký")
        app.page.select_booking("FAMILY")
        panel = app.page.reduce(app.page.records["FAMILY"])
        assert panel.next_button.instate(["disabled"])
        for choice in panel.choices:
            choice.invoke()
        assert panel.next_button.instate(["disabled"])
        for choice in panel.choices[2:]:
            choice.invoke()
        assert not panel.next_button.instate(["disabled"])
        app.viewport.yview_moveto(1)
        root.update()
        capture("giam_khach", root)
        panel.next_button.invoke()
        form = app.page.draft
        enter(form.reason, "Hai người không đi")
        save(form)
        assert len(service.store.read()["bookings"]["FAMILY"]["passengers"]) == 5
        app.logout()
        login("DieuHanh", "demo-kiemthu")
        app.show("Yêu cầu hủy")
        app.page.status_filter.set("Giảm khách")
        app.page.refresh()
        app.page.select_booking("FAMILY")
        capture("duyet_giam", root)
        decision = app.page.resolve_reduction(app.page.records["FAMILY"], True)
        enter(decision.reason, "Đã xác minh")
        save(decision)
        row = service.store.read()["bookings"]["FAMILY"]
        assert [p["name"] for p in row["passengers"]] == ["Khách 2", "Khách 3", "Khách 4"]
        assert row["total"] == 2250000 and service.search(destination="Huế")[0]["remaining"] == 9
        app.show("Đơn đăng ký")
        app.page.select_booking("FAMILY")
        form = app.page.direct_cancel(app.page.records["FAMILY"])
        enter(form.reason, "Đổi kế hoạch")
        save(form)
        assert service.store.read()["bookings"]["FAMILY"]["status"] == "cancelled"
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
        "PASS - Admin/User, grouped navigation, 1920x1080 / 1280x820 / 1024x700 / 940x600, tour and itinerary edits, departure calendar, two-step booking and draft retention, invalid phone, no early write, duplicate confirmation, projected revenue 1040000, exports, cancellation policy, destinations, rescheduling, history, family reduction and direct cancellation."
    )
