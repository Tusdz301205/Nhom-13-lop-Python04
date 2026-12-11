"""Check the booking confirmation at a small window size and two Tk scales."""
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from auth import Session
from demo import load_demo
from gui.app import MainWindow
from service import TourService
from storage import JsonStore
from tests.gui_progress import enter
from tests.tk_workspace import create_window


class ConfirmationLayoutTests(unittest.TestCase):
    def test_long_family_form_can_scroll_and_confirm_at_two_scales(self):
        for dpi in (96, 144):
            with self.subTest(dpi=dpi), TemporaryDirectory() as directory:
                folder = Path(directory)
                load_demo(folder)
                window = create_window()
                previous_scale = window.tk.call("tk", "scaling")
                try:
                    window.tk.call("tk", "scaling", dpi / 72)
                    session = Session(folder / "accounts.json")
                    session.setup_admin("DieuHanh", "demo-kiemthu")
                    store = JsonStore(folder / "tours.json")
                    service = TourService(store, session)
                    app = MainWindow(window, service, session)
                    window.geometry("940x600+0+0")
                    session.login("DieuHanh", "demo-kiemthu")
                    app.home()
                    wizard = app.show_booking("HUE01")
                    contact = dict(code="FAM", name="Gia đình Mai", phone="0901234567", email="mai@example.org")
                    for key, value in contact.items():
                        enter(wizard.entries[key], value)
                    names = ["Nguyễn Hoàng Minh Anh " * 5 + str(i) for i in range(4)]
                    for name in names:
                        enter(wizard.person_name, name)
                        wizard.person_birth.set_date(date(1990, 1, 1))
                        wizard.add_person()
                    wizard.save_button.invoke()
                    window.update()
                    self.assertEqual(wizard.step, 1, wizard.error.cget("text"))
                    self.assertEqual([p["name"] for p in wizard.displayed["passengers"]], names)
                    viewport = app.viewport
                    button = wizard.save_button
                    self.assertTrue(button.winfo_ismapped())
                    for control_pos, size, view_pos, extent in (
                        (button.winfo_rootx(), button.winfo_width(), viewport.winfo_rootx(), viewport.winfo_width()),
                        (button.winfo_rooty(), button.winfo_height(), viewport.winfo_rooty(), viewport.winfo_height()),
                    ):
                        self.assertGreaterEqual(control_pos, view_pos)
                        self.assertLessEqual(control_pos + size, view_pos + extent)
                    viewport.yview_moveto(1)
                    window.update_idletasks()
                    self.assertGreaterEqual(viewport.yview()[1], 0.99)
                    viewport.yview_moveto(0)
                    button.invoke()
                    order = store.read()["bookings"]["FAM"]
                    self.assertEqual((len(order["passengers"]), order["total"]), (4, 3_000_000))
                    dep = next(row for row in service.search() if row["code"] == "HUE01")
                    self.assertEqual(dep["remaining"], 8)
                finally:
                    window.tk.call("tk", "scaling", previous_scale)
                    window.destroy()
