"""Capture and exercise a workspace stage using published tours and a temporary JSON store."""
import argparse
import hashlib
import json
from datetime import date, datetime, timedelta
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

import tkinter as tk
from tkinter import messagebox, ttk
from PIL import ImageGrab


def enter(widget, text):
    widget.delete(0, "end")
    widget.insert(0, text)


def capture(root, output, name):
    root.update()
    root.deiconify()
    root.lift()
    root.attributes("-topmost", True)
    root.event_generate("<Motion>", warp=True, x=25, y=18)
    root.update()
    root.after(250, root.quit)
    root.mainloop()
    shot = ImageGrab.grab(window=root.winfo_id()) if sys.platform == "win32" else None
    if shot is None or shot.convert("L").getextrema()[0] == shot.convert("L").getextrema()[1]:
        x, y = root.winfo_rootx(), root.winfo_rooty()
        shot = ImageGrab.grab(bbox=(x, y, x + root.winfo_width(), y + root.winfo_height()))
    assert shot.convert("L").getextrema()[0] != shot.convert("L").getextrema()[1], name
    shot.save(output / (name + ".png"))
    root.attributes("-topmost", False)


def select_record(page, code):
    if hasattr(page, "select_booking"):
        page.select_booking(code)
    elif hasattr(page, "open_departure"):
        page.open_departure(code)
    else:
        page.table.tree.selection_set(code)
        page.table.tree.event_generate("<<TreeviewSelect>>")


def exercise(stage, output, baseline=False):
    from auth import Session
    from gui.app import TourApp
    from main import enable_windows_dpi
    from published_catalog import CATALOG, open_tour_store
    from service import TourService

    enable_windows_dpi()
    output.mkdir(parents=True, exist_ok=True)
    catalog_digest = hashlib.sha256(CATALOG.read_bytes()).hexdigest()
    checks = []
    with TemporaryDirectory(prefix="tour-workspace-evidence-") as temp:
        directory = Path(temp)
        store = open_tour_store(directory)
        session = Session(directory / "accounts.json")
        session.setup_admin("DieuHanh", "evidence-private-123")
        session.login("DieuHanh", "evidence-private-123")
        service = TourService(store, session)
        published = store.read()["tours"]
        assert len(published) == 19
        assert published["SG-GT"]["active"] and len(published["SG-GT"]["itinerary"]) == 2
        tomorrow = (datetime.now() + timedelta(days=14)).replace(hour=7, minute=30, second=0, microsecond=0)
        for code, tour in (("SGGT01", "SG-GT"), ("HN01", "HN-HTTL")):
            service.create_departure(code, tour, tomorrow.isoformat(), 12)
            service.set_departure_open(code, True)
        contact = dict(name="Nguyễn An", email="nguyen.an@example.com", phone="0901234567")
        passengers = [dict(name="Nguyễn An", birth_date="1990-01-01")]
        root = tk.Tk()
        errors = []
        root.report_callback_exception = lambda kind, error, tb: errors.append(str(error))
        app = TourApp(root, service, session)
        app.home()
        try:
            for size in ("1280x820", "1024x700", "940x600"):
                root.geometry(size)
                root.update()
                suffix = size
                if stage == "A":
                    page = app.show("Quản lý Tour")
                    page.select_tour("SG-GT")
                    root.update()
                    assert page.table.selected() == "SG-GT"
                    capture(root, output, "tour_" + suffix)
                    if hasattr(page, "sections"):
                        page.sections.select(1)
                        capture(root, output, "tour_ong_lich_trinh_" + suffix)
                        page.sections.select(2)
                        capture(root, output, "tour_ong_chuyen_di_" + suffix)
                        page.sections.select(0)
                    page.select_tour("PN-GT2")
                    root.update()
                    assert page.table.selected() == "PN-GT2"
                    capture(root, output, "tour_hai_ngay_" + suffix)
                    enter(page.query, "SG-GT")
                    page.refresh()
                    root.update()
                    page.select_tour("SG-GT")
                    assert page.table.selected() == "SG-GT"
                    if hasattr(page, "tour_list"):
                        assert list(page.tour_list.rows) == ["SG-GT"]
                    else:
                        assert page.table.tree.get_children() == ("SG-GT",)
                    capture(root, output, "tour_loc_" + suffix)
                    if not baseline:
                        enter(page.query, "zz-no-such-tour")
                        page.refresh()
                        root.update()
                        assert not page.tour_list.rows and page.selected_code is None
                        capture(root, output, "tour_trong_" + suffix)
                    enter(page.query, "")
                    page.refresh()
                    checks.append("Tour selection and search executed at " + size)
                elif stage == "B":
                    wizard = app.show_booking("SGGT01")
                    root.update()
                    capture(root, output, "chon_chuyen_" + suffix)
                    assert wizard.step == 0
                    initial = len(store.read()["bookings"])
                    wizard.next()
                    assert wizard.step == 1
                    for key, value in contact.items():
                        enter(wizard.entries[key], value)
                    enter(wizard.entries["code"], "UX" + suffix.replace("x", ""))
                    enter(wizard.person_name, passengers[0]["name"])
                    wizard.person_birth.set_date(date(1990, 1, 1))
                    wizard.add_person()
                    first_price = wizard.quote()["total"]
                    enter(wizard.person_name, "Trần Bình")
                    wizard.person_birth.set_date(date(1992, 5, 20))
                    wizard.add_person()
                    assert wizard.quote()["total"] == first_price * 2
                    capture(root, output, "hanh_khach_" + suffix)
                    wizard.next()
                    assert wizard.step == 2
                    capture(root, output, "dich_vu_" + suffix)
                    wizard.back()
                    assert wizard.entries["name"].get() == contact["name"]
                    assert len(wizard.passengers) == 2
                    wizard.next()
                    wizard.next()
                    assert wizard.step == 3
                    assert len(store.read()["bookings"]) == initial
                    assert wizard.displayed["total"] == first_price * 2
                    capture(root, output, "xac_nhan_" + suffix)
                    wizard.next()
                    wizard.next()
                    assert wizard.saved
                    assert len(store.read()["bookings"]) == initial + 1
                    capture(root, output, "da_dang_ky_" + suffix)
                    checks.append("Four steps, price update, retained draft, no early write, one final booking at " + size)
                elif stage == "C":
                    page = app.show("Lịch trình")
                    page.select_tour("SG-GT")
                    root.update()
                    capture(root, output, "lich_trinh_ngay_1_" + suffix)
                    if hasattr(page, "day_tabs"):
                        page.day_tabs.select(1)
                    elif hasattr(page, "select_day"):
                        page.select_day(2)
                    else:
                        page.days.set("2")
                        page.render_timeline()
                    root.update()
                    assert str(page.days.get()) == "2"
                    capture(root, output, "lich_trinh_ngay_2_" + suffix)
                    assert page.record["code"] == "SG-GT"
                    assert len(page.canvas.find_all()) > 1
                    if hasattr(page, "select_day"):
                        day_two = published["SG-GT"]["itinerary"][1]["activities"]
                        route_text = [page.canvas.itemcget(item, "text") for item in page.canvas.find_all()
                                      if page.canvas.type(item) == "text"]
                        for activity in day_two:
                            assert activity["place"] in route_text, (size, route_text)
                        first_day_only = {a["place"] for a in published["SG-GT"]["itinerary"][0]["activities"]} - {a["place"] for a in day_two}
                        assert not first_day_only.intersection(route_text), route_text
                        unchanged = store.read()
                        page.select_tour("PN-GT2")
                        page.select_day(2)
                        editor = page.select_activity("1-0")
                        root.update()
                        original_description = editor.entries["description"].get()
                        enter(editor.entries["description"], original_description + " thay đổi kiểm thử")
                        with patch.object(messagebox, "askyesno", return_value=False):
                            page.day_tabs.select(0)
                            root.update()
                        assert str(page.days.get()) == "2" and page.editor is editor
                        root.update()
                        assert str(page.days.get()) == "2" and page.editor is editor
                        capture(root, output, "lich_trinh_chinh_sua_" + suffix)
                        page.cancel_activity()
                        root.update()
                        assert page.editor is None and store.read() == unchanged
                        page.select_day(1)
                        assert str(page.days.get()) == "1"
                        checks.append("Current-day route, adjacent activity edit, keep draft and discard without write at " + size)
                    checks.append("Published two-day timeline selection and route at " + size)
                else:
                    existing = store.read()["bookings"]
                    if "UXDETAIL" not in existing:
                        service.book("UXDETAIL", "SGGT01", contact, passengers)
                        service.request_cancel("UXDETAIL", "Khách thay đổi ngày đi, dữ liệu kiểm thử")
                    app.show("Tổng quan")
                    capture(root, output, "tong_quan_" + suffix)
                    def all_widgets(parent):
                        for child in parent.winfo_children():
                            yield child
                            yield from all_widgets(child)
                    pending_actions = [w for w in all_widgets(app.content)
                                       if isinstance(w, ttk.Button) and w.cget("text") == "Xử lý"]
                    if pending_actions:
                        pending_actions[0].invoke()
                        root.update()
                        assert app.current == "Yêu cầu hủy" and app.page.selected_code == "UXDETAIL"
                        checks.append("Dashboard pending task opens selected request at " + size)
                    page = app.show("Đợt khởi hành")
                    select_record(page, "SGGT01")
                    root.update()
                    capture(root, output, "khoi_hanh_" + suffix)
                    page = app.show("Đơn đăng ký")
                    select_record(page, "UXDETAIL")
                    root.update()
                    capture(root, output, "don_dang_ky_" + suffix)
                    page = app.show("Yêu cầu hủy")
                    select_record(page, "UXDETAIL")
                    root.update()
                    capture(root, output, "yeu_cau_huy_" + suffix)
                    report = app.show("Thống kê")
                    capture(root, output, "thong_ke_" + suffix)
                    assert sum(row["passengers"] for row in report.rows) == 1
                    assert sum(row["revenue"] for row in report.rows) == store.read()["bookings"]["UXDETAIL"]["total"]
                    notebooks = [w for w in report.winfo_children() if isinstance(w, ttk.Notebook)]
                    if notebooks:
                        notebooks[0].select(1)
                        root.update()
                        assert report.table.tree.winfo_ismapped()
                        capture(root, output, "thong_ke_bang_" + suffix)
                        notebooks[0].select(0)
                    checks.append("Dashboard, departure, order, cancellation and report at " + size)
                assert not errors, errors
            if stage == "D" and not baseline:
                root.geometry("1280x820")
                before_rejection = store.read()["bookings"]["UXDETAIL"]["total"]
                cancellation = app.show("Yêu cầu hủy")
                select_record(cancellation, "UXDETAIL")
                decision = cancellation.resolve(False)
                enter(decision.reason, "Khách xác nhận tiếp tục chuyến đi")
                decision.save_button.invoke()
                root.update()
                order = store.read()["bookings"]["UXDETAIL"]
                assert order["status"] == "confirmed" and not order["cancel_request"]
                assert order["total"] == before_rejection
                assert next(d for d in service.search() if d["code"] == "SGGT01")["remaining"] == 11
                bookings = app.show("Đơn đăng ký")
                select_record(bookings, "UXDETAIL")
                capture(root, output, "huy_tu_choi")
                original_order = store.read()["bookings"]["UXDETAIL"]
                amendment = bookings.amend()
                enter(amendment.person_name, "Bản nháp hành khách")
                with patch.object(messagebox, "askyesno", return_value=False):
                    assert app.show("Tổng quan") is None
                    root.update()
                assert app.page is bookings and amendment.person_name.get() == "Bản nháp hành khách"
                capture(root, output, "don_dieu_chinh")
                bookings = app.show("Đơn đăng ký")
                select_record(bookings, "UXDETAIL")
                root.update()
                assert store.read()["bookings"]["UXDETAIL"] == original_order
                checks.append("Unsaved passenger amendment retained on refusal and discarded with no write after confirmation")
                request = bookings.request()
                enter(request.reason, "Khách xác nhận không thể tham gia chuyến đi")
                request.save_button.invoke()
                root.update()
                assert store.read()["bookings"]["UXDETAIL"]["cancel_request"]
                cancellation = app.show("Yêu cầu hủy")
                select_record(cancellation, "UXDETAIL")
                decision = cancellation.resolve(True)
                enter(decision.reason, "Chấp thuận yêu cầu của khách")
                decision.save_button.invoke()
                root.update()
                order = store.read()["bookings"]["UXDETAIL"]
                assert order["status"] == "cancelled"
                assert next(d for d in service.search() if d["code"] == "SGGT01")["remaining"] == 12
                bookings = app.show("Đơn đăng ký")
                select_record(bookings, "UXDETAIL")
                capture(root, output, "don_da_huy")
                checks.append("Inline rejection retains order and seats, new request then approval returns all 12 seats")
            session.create_user("NhanVien", "evidence-staff-123")
            session.logout()
            session.login("NhanVien", "evidence-staff-123")
            app.home()
            assert "Thống kê" not in app.nav_buttons
            assert "Tài khoản" in app.nav_buttons
            capture(root, output, "nhan_vien")
            assert store.read()["tours"] == published
            assert hashlib.sha256(CATALOG.read_bytes()).hexdigest() == catalog_digest
            checks.append("Staff permissions and immutable published catalog verified")
            assert not errors, errors
        finally:
            root.destroy()
    result = dict(stage=stage, gui_mode="preserved baseline" if baseline else "current working GUI", time=datetime.now().isoformat(timespec="seconds"),
                  catalog_sha256=catalog_digest, tour="SG-GT",
                  catalog_count=19, data_scope="Separate temporary JSON store",
                  note="Published tours are unchanged. Departures, accounts and contact transactions were created for this GUI verification.",
                  checks=checks)
    (output / ("verification_" + stage + ".json")).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print("PASS", stage, *checks, sep="\n")


def service_fixture(output):
    """A separate regression fixture shows selectable extras absent from published active tours."""
    from auth import Session
    from demo import load_demo
    from gui.app import TourApp
    from main import enable_windows_dpi
    from service import TourService
    from storage import JsonStore

    enable_windows_dpi()
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="tour-services-fixture-") as temp:
        directory = Path(temp)
        load_demo(directory)
        session = Session(directory / "accounts.json")
        session.setup_admin("KiemThu", "services-fixture-123")
        session.login("KiemThu", "services-fixture-123")
        service = TourService(JsonStore(directory / "tours.json"), session)
        root = tk.Tk()
        try:
            app = TourApp(root, service, session)
            app.home()
            root.geometry("1280x820")
            wizard = app.show_booking("HUE01")
            wizard.next()
            for key, value in dict(name="Nguyễn An", email="nguyen.an@example.com", phone="0901234567").items():
                enter(wizard.entries[key], value)
            enter(wizard.person_name, "Nguyễn An")
            wizard.person_birth.set_date(date(1990, 1, 1))
            wizard.add_person()
            wizard.next()
            before = wizard.quote()["total"]
            assert len(wizard.selected_services) == 2
            for widget in wizard.selected_services.values():
                widget.invoke()
            after = wizard.quote()["total"]
            assert after == 1040000 and after > before
            assert not service.list_bookings()
            capture(root, output, "services_test_fixture")
            (output / "verification_services_fixture.json").write_text(
                json.dumps(dict(data_scope="Separate synthetic regression fixture, isolated temporary JSON",
                                ticket=before, services=after-before, total=after,
                                booked=False, description="Actual GUI actions select two extra services and update quotation."),
                           ensure_ascii=False, indent=2), encoding="utf-8")
            print("PASS services fixture", before, after-before, after)
        finally:
            root.destroy()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("A", "B", "C", "D"), required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--service-fixture", action="store_true", help="Capture separate synthetic regression fixture showing service selection")
    parser.add_argument("--baseline-gui", type=Path, help="Directory containing the preserved gui package")
    args = parser.parse_args()
    if args.baseline_gui:
        sys.path.insert(0, str(args.baseline_gui.resolve()))
    with patch.object(messagebox, "askyesno", return_value=True), patch.object(messagebox, "showerror", side_effect=AssertionError):
        if args.service_fixture:
            service_fixture(args.output)
        else:
            exercise(args.stage, args.output, baseline=args.baseline_gui is not None)
