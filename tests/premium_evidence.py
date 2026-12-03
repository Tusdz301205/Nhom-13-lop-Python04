"""Sand & Sage acceptance evidence from real Tk windows and isolated JSON stores."""
import argparse
import ast
import json
import sys
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import tkinter as tk
from tkinter import ttk, messagebox

from PIL import ImageGrab
from tests.workspace_evidence import enter


PREMIUM = False
CURRENT_SECTION = ""
INTERACTIONS = []


def capture_window(root, output, name):
    """Capture only the task window without activating it or moving the pointer."""
    print("Capturing", name, flush=True)
    root.update()
    requested = name.rsplit("_", 1)[-1]
    if requested in SIZES:
        width, height = map(int, requested.split("x"))
        assert (root.winfo_width(), root.winfo_height()) == (width, height), (name, root.geometry())
    shot = None
    for attempt in range(3):
        root.after(180, root.quit)
        root.mainloop()
        candidate = ImageGrab.grab(window=root.winfo_id())
        low, high = candidate.convert("L").getextrema()
        if low != high:
            shot = candidate
            break
    if shot is None:
        raise RuntimeError("Window capture returned a uniform frame: " + name)
    shot.save(output / (name + ".png"))

def page_named(root, name):
    return next(w for w in descendants(root) if type(w).__name__ == name)


def capture(root, output, name):
    if PREMIUM and name == "nhan_vien":
        name = "nhan_vien_" + CURRENT_SECTION
    if PREMIUM and (name.startswith("tour_ong_") or name.startswith("tour_gia_dich_vu_")):
        tour = page_named(root, "TourView")
        if getattr(tour, "compact", False):
            tour.detail_open = True
            tour.arrange_panels()
            root.update()
    if PREMIUM and name.startswith("tour_ong_chuyen_di_"):
        page = page_named(root, "TourView")
        tab = next(tab for tab in page.sections.tabs() if page.sections.tab(tab, "text") == "Đợt khởi hành")
        page.sections.select(tab)
        root.update()
    if PREMIUM and (name in {"tour_" + size for size in SIZES} or name.startswith("tour_hai_ngay_")):
        page = page_named(root, "TourView")
        root.update()
        if getattr(page, "compact", False):
            page.detail_open = True
            page.arrange_panels()
            root.update()
            capture_window(root, output, name.replace("tour_", "tour_detail_"))
            page.detail_open = False
            page.arrange_panels()
            root.update()
            page.tour_list.reveal_selection()
        card = page.tour_list.cards[page.selected_code]
        canvas = page.tour_list.canvas
        viewport = page.app.viewport
        visible_top = max(canvas.winfo_rooty(), viewport.winfo_rooty())
        visible_bottom = min(canvas.winfo_rooty() + canvas.winfo_height(),
                             viewport.winfo_rooty() + viewport.winfo_height())
        if card.winfo_rooty() < visible_top - 3 or card.winfo_rooty() + card.winfo_height() > visible_bottom + 3:
            capture_window(root, Path(".report-qa"), "tour_selection_issue_" + name.rsplit("_", 1)[-1])
        assert card.winfo_rooty() >= visible_top - 3, (name, "selected top", card.winfo_rooty(), visible_top, canvas.yview(), canvas.cget("scrollregion"))
        assert card.winfo_rooty() + card.winfo_height() <= visible_bottom + 3, (name, "selected bottom", card.winfo_rooty() + card.winfo_height(), visible_bottom)
    if PREMIUM and name.startswith("lich_trinh_chinh_sua_"):
        page = page_named(root, "ItineraryView")
        editor = page.editor
        before = page.app.service.store.read()
        original_end = editor.entries["end"].get()
        enter(editor.entries["end"], "12:00")
        editor.check_times()
        root.update()
        assert editor.time_warning.cget("text")
        capture_window(root, output, name.replace("lich_trinh_chinh_sua_", "lich_trinh_canh_bao_"))
        assert page.app.service.store.read() == before
        enter(editor.entries["end"], original_end)
        editor.check_times()
        root.update()
        assert not editor.time_warning.cget("text")
        INTERACTIONS.append("Live overlap warning appears next to activity times and clears after correction at " + name)
    if PREMIUM and name.startswith("hanh_khach_"):
        wizard = page_named(root, "BookingWizard")
        before = wizard.quote()["total"]
        wizard.edit_person(0)
        enter(wizard.person_name, "Nguyễn An cập nhật")
        wizard.add_person()
        assert wizard.passengers[0]["name"] == "Nguyễn An cập nhật"
        assert wizard.quote()["total"] == before
        wizard.edit_person(0)
        enter(wizard.person_name, "Tên chưa lưu")
        wizard.cancel_person_edit()
        assert wizard.passengers[0]["name"] == "Nguyễn An cập nhật"
        INTERACTIONS.append("Passenger edited in place and cancel preserved saved draft at " + name)
    capture_window(root, output, name)
    if not PREMIUM:
        return
    if name in {"tour_" + size for size in SIZES}:
        page = page_named(root, "TourView")
        tab = next(tab for tab in page.sections.tabs() if page.sections.tab(tab, "text") == "Giá & Dịch vụ")
        page.sections.select(tab)
        if getattr(page, "compact", False):
            page.detail_open = True
            page.arrange_panels()
        root.update()
        assert page.sections.winfo_ismapped()
        assert page.sections.tab(page.sections.select(), "text") == "Giá & Dịch vụ"
        if getattr(page, "compact", False):
            viewport = page.app.viewport
            delta = page.sections.winfo_rooty() - viewport.winfo_rooty() - 12
            total = max(1, page.app.content.winfo_height())
            viewport.yview_moveto(max(0, (viewport.canvasy(0) + delta) / total))
            root.update()
        capture_window(root, output, name.replace("tour_", "tour_gia_dich_vu_"))
        page.sections.select(0)
        page.app.viewport.yview_moveto(0)
        if getattr(page, "compact", False):
            page.detail_open = False
            page.arrange_panels()
        root.update()
        INTERACTIONS.append("Photo tour dossier and all four detail tabs rendered at " + name)
    if name.startswith("tour_loc_"):
        page = page_named(root, "TourView")
        page.query.clear_search()
        root.update()
        assert page.query.get() == "" and len(page.tour_list.rows) == 19, (page.query.get(), len(page.tour_list.rows), list(page.tour_list.rows))
        capture_window(root, output, name.replace("tour_loc_", "tour_xoa_tim_"))
        INTERACTIONS.append("Search clear restored all 19 published tours at " + name)
    if name.startswith("khoi_hanh_"):
        page = page_named(root, "DepartureView")
        records = list(page.records.values())
        chosen = datetime.fromisoformat(records[0]["starts_at"]).date()
        page.use_day.set(True)
        page.day.set_date(chosen)
        page.refresh()
        root.update()
        assert len(page.records) == 2
        from datetime import timedelta
        page.day.set_date(chosen + timedelta(days=1))
        page.refresh()
        root.update()
        assert not page.records
        capture_window(root, output, name.replace("khoi_hanh_", "khoi_hanh_loc_trong_"))
        page.clear_filters()
        root.update()
        assert len(page.records) == 2
        INTERACTIONS.append("Selected date filter and reset verified at " + name)
    if name.startswith("da_dang_ky_"):
        wizard = page_named(root, "BookingWizard")
        assert wizard.saved and wizard.entries["code"].get().strip() in wizard.app.last_toast
        INTERACTIONS.append("Saved booking shows noninterrupting toast at " + name)
    if name == "don_da_huy":
        bookings = page_named(root, "BookingView")
        record = bookings.app.service.store.read()["bookings"]["UXDETAIL"]
        actions = {item["action"] for item in record["history"]}
        assert {"cancel_rejected", "cancel_approved"}.issubset(actions)
        cancellation = bookings.app.show("Yêu cầu hủy")
        cancellation.status_filter.set("Đã xử lý")
        cancellation.refresh()
        cancellation.select_booking("UXDETAIL")
        root.update()
        assert cancellation.selected_code == "UXDETAIL"
        capture_window(root, output, "yeu_cau_da_xu_ly")
        INTERACTIONS.append("Processed cancellation filter shows the selected order with actual rejection and approval history")


SIZES = ("1280x820", "1024x700", "940x600")


def descendants(parent):
    for widget in parent.winfo_children():
        yield widget
        yield from descendants(widget)


def shell(output, baseline):
    from auth import Session
    from gui.app import TourApp
    from main import enable_windows_dpi
    from published_catalog import open_tour_store
    from service import TourService

    output.mkdir(parents=True, exist_ok=True)
    enable_windows_dpi()
    checks = []
    with TemporaryDirectory(prefix="sand-sage-shell-") as folder:
        directory = Path(folder)
        session = Session(directory / "accounts.json")
        session.setup_admin("DieuHanh", "premium-private-123")
        root = tk.Tk()
        errors = []
        root.report_callback_exception = lambda kind, error, tb: errors.append(str(error))
        service = TourService(open_tour_store(directory), session)
        original_tours = service.store.read()["tours"]
        try:
            app = TourApp(root, service, session)
            for size in SIZES:
                root.geometry(size)
                root.update()
                enter(app.login_username, "DieuHanh")
                enter(app.login_password, "premium-private-123")
                if not baseline:
                    assert app.login_password.cget("show")
                    app.login_show_password.invoke()
                    assert not app.login_password.cget("show")
                    app.login_show_password.invoke()
                    assert app.login_password.cget("show")
                    enter(app.login_password, "wrong-private-password")
                    app.login_button.invoke()
                    root.update()
                    assert app.login_error.cget("text") and session.role is None
                    assert app.login_username.get() == "DieuHanh"
                    capture_window(root, output, "dang_nhap_loi_" + size)
                    app.login_screen()
                    root.update()
                    enter(app.login_username, "DieuHanh")
                    enter(app.login_password, "premium-private-123")
                    checks.append("Show/hide password and inline rejected login preserve username at " + size)
                capture(root, output, "dang_nhap_" + size)
                app.login_password.focus_force()
                app.login_password.event_generate("<Return>")
                root.update()
                assert session.role == "Admin" and app.current == "Tổng quan"
                capture(root, output, "shell_" + size)
                page = app.show("Tài khoản")
                root.update()
                capture(root, output, "tai_khoan_" + size)
                assert any(user["username"].casefold() == "dieuhanh" for user in session.list_users())
                assert not errors, errors
                app.logout()
                root.update()
                checks.append("Keyboard Admin login, account page, logout and shell at " + size)
            enter(app.login_username, "DieuHanh")
            enter(app.login_password, "premium-private-123")
            app.login_button.invoke()
            root.update()
            if baseline:
                session.create_user("NhanVien", "premium-staff-123")
            else:
                accounts = app.show("Tài khoản")
                draft = accounts.create()
                enter(draft.entries["username"], "NhanVien")
                enter(draft.entries["password"], "123")
                draft.save_button.invoke()
                root.update()
                assert draft.error.cget("text")
                assert draft.entries["username"].get() == "NhanVien"
                enter(draft.entries["password"], "premium-staff-123")
                draft.save_button.invoke()
                root.update()
                assert any(u["username"].casefold() == "nhanvien" for u in session.list_users())
                assert app.last_toast
                capture(root, output, "tai_khoan_tao_nhan_vien")
                checks.append("Inline create account rejects weak password, preserves input and then saves with toast")
            app.logout()
            root.update()
            enter(app.login_username, "NhanVien")
            enter(app.login_password, "premium-staff-123")
            app.login_button.invoke()
            root.update()
            assert session.role == "User" and "Thống kê" not in app.nav_buttons
            assert "Tài khoản" in app.nav_buttons
            page = app.show("Tài khoản")
            root.update()
            capture(root, output, "tai_khoan_nhan_vien")
            if not baseline:
                draft = page.password()
                for key, value in dict(old="premium-staff-123", new="premium-staff-next-123", confirm="different-private-password").items():
                    enter(draft.entries[key], value)
                draft.save_button.invoke()
                root.update()
                assert draft.error.cget("text")
                assert draft.entries["new"].get() == "premium-staff-next-123"
                enter(draft.entries["confirm"], "premium-staff-next-123")
                draft.save_button.invoke()
                root.update()
                assert app.last_toast
                capture(root, output, "tai_khoan_doi_mat_khau")
                app.logout()
                root.update()
                enter(app.login_username, "NhanVien")
                enter(app.login_password, "premium-staff-next-123")
                app.login_password.focus_force()
                app.login_password.event_generate("<Return>")
                root.update()
                assert session.role == "User"
                checks.append("Staff inline password mismatch retained input, then save and keyboard re-login with changed password succeeded")
            try:
                session.require("Admin")
            except PermissionError:
                pass
            else:
                raise AssertionError("Staff unexpectedly has Admin service permissions")
            assert service.store.read()["tours"] == original_tours
            assert not errors, errors
            checks.append("Staff navigation and Service permissions verified; published catalog unchanged")
        finally:
            root.destroy()
    (output / "verification_shell.json").write_text(json.dumps(dict(
        time=datetime.now().isoformat(timespec="seconds"),
        gui_mode="preserved baseline" if baseline else "current working GUI",
        catalog_count=19, data_scope="Temporary accounts and JSON, immutable published tour catalog",
        checks=checks), ensure_ascii=False, indent=2), encoding="utf-8")
    print("PASS shell", *checks, sep="\n")


def audit(output, snapshot):
    root = Path.cwd()
    paths = list(root.glob("*.py"))
    for folder in ("models", "services"):
        paths.extend((root / folder).glob("*.py"))
    paths.extend((snapshot / "gui").glob("*.py"))
    classes = []
    for path in paths:
        classes.extend(dict(name=node.name, file=str(path)) for node in ast.walk(ast.parse(path.read_text(encoding="utf-8-sig"))) if isinstance(node, ast.ClassDef))
    skills = [p.name for p in (root / "skills").iterdir() if p.is_dir()]
    photos = [str(p.relative_to(snapshot)) for folder in ("assets", "gui", "catalog")
              if (snapshot / folder).exists() for p in (snapshot / folder).rglob("*")
              if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")]
    result = dict(snapshot=str(snapshot), class_count=len(classes), classes=classes,
                  skill_directories=skills, existing_images=photos,
                  dependencies=(root / "requirements.txt").read_text(encoding="utf-8"),
                  source_note="GUI source counted from the preserved snapshot, business modules from unchanged working sources.")
    output.mkdir(parents=True, exist_ok=True)
    (output / "baseline_audit.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print("BASELINE", len(classes), "classes", len(skills), "skill directories", len(photos), "images")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--baseline-gui", type=Path)
    parser.add_argument("--section", choices=("shell", "A", "B", "C", "D", "services"), required=True)
    args = parser.parse_args()
    if args.baseline_gui:
        sys.path.insert(0, str(args.baseline_gui.resolve()))
    global PREMIUM, CURRENT_SECTION
    PREMIUM = not bool(args.baseline_gui)
    CURRENT_SECTION = args.section
    if args.baseline_gui and args.section == "shell":
        audit(args.output, args.baseline_gui)
    import tests.workspace_evidence as evidence
    evidence.capture = capture
    from tests.workspace_evidence import exercise, service_fixture
    with patch.object(messagebox, "askyesno", return_value=True), patch.object(messagebox, "showerror", side_effect=AssertionError):
        if args.section == "shell":
            shell(args.output, bool(args.baseline_gui))
        elif args.section == "services":
            service_fixture(args.output)
        else:
            exercise(args.section, args.output, baseline=bool(args.baseline_gui))
    if INTERACTIONS:
        (args.output / ("interaction_" + args.section + ".json")).write_text(
            json.dumps(dict(checks=INTERACTIONS), ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    import faulthandler
    faulthandler.dump_traceback_later(90, repeat=True)
    try:
        main()
    finally:
        faulthandler.cancel_dump_traceback_later()
