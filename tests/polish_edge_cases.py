"""Supplemental actual-window edge checks against an isolated published catalog."""
import json
from copy import deepcopy
from datetime import datetime,timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import tkinter as tk
from PIL import ImageGrab
from auth import Session
from published_catalog import open_tour_store
from service import TourService
from gui.app import MainWindow
from tests.workspace_evidence import enter
from main import enable_windows_dpi


def run():
    output=Path("docs/evidence/polish_after")
    class Checks(list):
        def append(self, text):
            print(text,flush=True)
            super().append(text)
    checks=Checks()
    enable_windows_dpi()
    root=tk.Tk()
    errors=[]
    root.report_callback_exception=lambda kind,error,tb:errors.append(str(error))
    with TemporaryDirectory() as temp:
        folder=Path(temp)
        session=Session(folder/"accounts.json")
        session.setup_admin("Edge","private-123")
        store=open_tour_store(folder)
        service=TourService(store,session)
        app=MainWindow(root,service,session)
        root.geometry("940x600")
        root.update()
        enter(app.login_username,"A"*160)
        app.login_button.invoke()
        root.update()
        assert app.login_error.cget("text") and app.login_username.get()=="A"*160
        checks.append("Login empty password retains long username and reports inline")
        session.login("Edge","private-123")
        app.home()
        root.update()
        assert not service.list_bookings() and not service.search()
        checks.append("Dashboard empty departures and bookings renders at 940x600")
        page=app.show("Yêu cầu hủy");root.update()
        assert not page.records
        checks.append("Cancellation empty pending queue renders")
        page=app.show("Đơn đăng ký");root.update()
        assert not page.records
        checks.append("Orders empty collection renders")
        page=app.show("Đợt khởi hành");root.update()
        assert not page.records
        checks.append("Departure empty collection renders")
        tour=deepcopy(service.list_tours()[0])
        tour["name"]="Hành trình tham quan di sản cùng gia đình nhiều thế hệ tại miền Trung " * 3
        tour["destination"]="Huế và các địa điểm tham quan có tên dài " * 3
        tour["itinerary"][0]["activities"][0]["place"]="Điểm đến có tên dài để kiểm tra hiển thị " * 5
        service.save_tour(**tour)
        page=app.show("Quản lý Tour");root.update()
        page.select_tour(tour["code"]);root.update()
        assert page.selected_code==tour["code"]
        assert page.detail.winfo_width()<=app.viewport.winfo_width()
        checks.append("Tour long title and destination render in compact full-width detail")
        page=app.show("Lịch trình");page.select_tour(tour["code"]);root.update()
        assert page.record["itinerary"][0]["activities"][0]["place"]==tour["itinerary"][0]["activities"][0]["place"]
        checks.append("Itinerary long place data preserved and rendered")
        service.set_tour_active(tour["code"],True)
        departure="EDGE"
        service.create_departure(departure,tour["code"],(datetime.now()+timedelta(days=21)).isoformat(timespec="seconds"),12)
        service.set_departure_open(departure,True)
        contact=dict(name="Nguyễn Thị Người Liên Hệ Có Tên Dài "*6,email="long.contact@example.com",phone="0901234567")
        passengers=[dict(name="Nguyễn Văn Hành Khách Có Tên Dài "*5,birth_date="1990-01-01")]
        service.book("EDGEBOOK",departure,contact,passengers,[])
        page=app.show("Đơn đăng ký");page.select_booking("EDGEBOOK");root.update()
        assert page.records["EDGEBOOK"]["contact"]==contact
        assert page.detail_card.winfo_width()<=app.viewport.winfo_width()
        root.after(180,root.quit);root.mainloop()
        ImageGrab.grab(window=root.winfo_id()).save(output/"edge_long_order_940x600.png")
        checks.append("Order long contact/passenger names remain complete in record and detail fits viewport")
        service.request_cancel("EDGEBOOK","Lý do hủy dài cần hiển thị đầy đủ trong hồ sơ "*12)
        page=app.show("Yêu cầu hủy");page.select_booking("EDGEBOOK");root.update()
        assert page.records["EDGEBOOK"]["cancel_request"]==("Lý do hủy dài cần hiển thị đầy đủ trong hồ sơ "*12).strip()
        checks.append("Cancellation long reason preserved in selected compact detail")
        wizard=app.show_booking(departure);root.update()
        wizard.next()
        for key,value in contact.items():enter(wizard.entries[key],value)
        enter(wizard.entries["phone"],"invalid")
        wizard.next();root.update()
        assert wizard.step==1 and wizard.entries["name"].get()==contact["name"]
        checks.append("Wizard invalid phone retains long contact and remains at passenger step")
        with patch("tkinter.messagebox.askyesno",return_value=True):
            page=app.show("Thống kê");root.update()
        enter(page.month,"invalid")
        prior=list(page.rows)
        with patch("gui.reports.filedialog.asksaveasfilename") as chooser:
            page.export("csv")
            assert not chooser.called and page.rows==prior
        checks.append("Report invalid period prevents export dialog and preserves rows")
        page.month.delete(0,"end");page.apply_period()
        enter(page.query,"no matching record");root.update()
        assert not page.rows
        checks.append("Report no-results search clears visible data")
        page=app.show("Tài khoản");root.update()
        enter(page.query,"no matching account");page.refresh();root.update()
        assert not page.table.tree.get_children()
        draft=page.password()
        enter(draft.entries["old"],"private-123")
        enter(draft.entries["new"],"new-private-123")
        enter(draft.entries["confirm"],"mismatch")
        draft.save_button.invoke();root.update()
        assert draft.entries["new"].get()=="new-private-123" and draft.entries["confirm"].instate(["invalid"])
        checks.append("Account no-results search and mismatched confirmation preserve draft and mark invalid field")
        assert not errors,errors
    root.destroy()
    (output/"edge_cases.json").write_text(json.dumps(dict(checks=checks,callback_errors=errors,
        scope="Actual native Windows Tk at 940x600; all operational data in temporary JSON",
        limitation="Long text checked for preserved values and containment; screenshot reviewed separately. No first-time user study."),ensure_ascii=False,indent=2),encoding="utf8")
    print("PASS",len(checks))

if __name__=="__main__":
    run()
