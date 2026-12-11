"""Chương trình HTML dùng snapshot, giữ tiếng Việt và bảo vệ tệp đã có."""
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from gui.program_export import export_program
from gui.catalog import ItineraryView
from gui.departures import DepartureView
from program_export import render_program
from tests import test_phase2_departures as baseline
from tests.tk_workspace import create_window


class ProgramExportTests(unittest.TestCase):
    setUp = baseline.DepartureTests.setUp

    def test_html_export_refuses_to_replace_json_store(self):
        before = self.store.path.read_bytes()
        with self.assertRaisesRegex(ValueError, "html"):
            self.service.export_program(self.store.path, tour_code="T1", overwrite=True)
        self.assertEqual(self.store.path.read_bytes(), before)

    def test_chronological_export_of_mixed_iso_time_formats(self):
        program = self.service.tour_program(tour_code="T1")
        day = program["tour"]["itinerary"][0]
        original = day["activities"][0]
        day["activities"] = [dict(original, start="084500", end="090000", place="Sau"),
                             dict(original, start="08:30", end="08:40", place="Trước")]
        content = render_program(program)
        self.assertLess(content.index(">Trước<"), content.index(">Sau<"))

    def test_one_day_vietnamese_and_html_escaping(self):
        draft = self.service.list_tours()[0]
        draft["name"] = "Huế <script>alert('x')</script> & gia đình"
        self.service.save_tour(**draft)
        before = self.store.path.read_bytes()
        target = self.store.path.with_name("chuong_trinh.html")
        self.session.role = "User"
        self.service.export_program(target, tour_code="T1")
        content = target.read_text("utf8")
        self.assertIn('<meta charset="utf-8">', content)
        self.assertIn("Huế &lt;script&gt;", content)
        self.assertNotIn("<script>", content)
        self.assertIn("Theo người", content)
        self.assertIn("Theo đơn", content)
        self.assertIn("Ngày 1", content)
        self.assertNotIn("Ngày 2", content)
        self.assertNotIn("Khách sạn", content)
        self.assertEqual(self.store.path.read_bytes(), before)

    def test_multiple_days_and_activities_in_time_order(self):
        program = self.service.tour_program(tour_code="T1")
        tour = program["tour"]
        activity = tour["itinerary"][0]["activities"][0]
        tour["days"] = 2
        tour["itinerary"] = [
            dict(day=2, activities=[dict(activity, place="Ngày cuối")]),
            dict(day=1, activities=[dict(activity, start="14:00", end="16:00", place="Buổi chiều"),
                                    dict(activity, place="Buổi sáng")]),
        ]
        content = render_program(program)
        self.assertLess(content.index("Ngày 1"), content.index("Ngày 2"))
        self.assertLess(content.index("Buổi sáng"), content.index("Buổi chiều"))
        self.assertLess(content.index("Buổi chiều"), content.index("Ngày cuối"))

    def test_departure_exports_locked_prices_and_services(self):
        self.service.book("B", "D1", self.contact, self.people)
        changed = self.service.list_tours()[0]
        changed["price_bands"][1]["price"] = 9999
        changed["services"][0]["price"] = 8888
        changed["itinerary"][0]["activities"][0]["place"] = "Địa điểm mới"
        self.service.save_tour(**changed)
        program = self.service.tour_program(departure_code="D1")
        self.assertEqual(program["tour"]["price_bands"][1]["price"], 100)
        self.assertEqual(program["tour"]["services"][0]["price"], 10)
        content = render_program(program)
        self.assertIn("D1", content)
        self.assertIn("2027-01-01T08:00", content)
        self.assertNotIn("Địa điểm mới", content)
        self.assertNotIn("9,999", content)

    def test_unlocked_departure_uses_current_allowed_services(self):
        self.service.create_departure("D2", "T1", "2027-01-02T08:00", 3, service_codes=["S1"])
        program = self.service.tour_program(departure_code="D2")
        self.assertEqual([line["code"] for line in program["tour"]["services"]], ["S1"])
        self.assertIn("tham khảo hiện tại", render_program(program))

    def test_existing_target_needs_explicit_overwrite_and_write_failure_retains_it(self):
        target = self.store.path.with_name("export.html")
        target.write_text("old", "utf8")
        with self.assertRaises(FileExistsError):
            self.service.export_program(target, tour_code="T1")
        self.assertEqual(target.read_text("utf8"), "old")
        with patch("program_export.os.replace", side_effect=PermissionError("read only")):
            with self.assertRaises(PermissionError):
                self.service.export_program(target, tour_code="T1", overwrite=True)
        self.assertEqual(target.read_text("utf8"), "old")
        self.assertEqual(list(target.parent.glob("export.html.*")), [])
        self.service.export_program(target, tour_code="T1", overwrite=True)
        self.assertIn("Tour thử", target.read_text("utf8"))

    def test_bad_path_or_unknown_tour_or_permission(self):
        with self.assertRaises(OSError):
            self.service.export_program(self.store.path.parent / "missing" / "x.html", tour_code="T1")
        for options in ({}, dict(tour_code="bad"), dict(tour_code="T1", departure_code="D1")):
            with self.subTest(options=options), self.assertRaises(ValueError):
                self.service.tour_program(**options)
        self.session.role = ""
        with self.assertRaises(PermissionError):
            self.service.tour_program(tour_code="T1")

    def test_gui_save_cancel_and_overwrite_confirmation(self):
        target = self.store.path.with_name("gui.html")
        app = SimpleNamespace(root=None, service=self.service)
        with patch("gui.program_export.filedialog.asksaveasfilename", return_value=""):
            self.assertIsNone(export_program(app, tour_code="T1"))
        target.write_text("old", "utf8")
        with patch("gui.program_export.filedialog.asksaveasfilename", return_value=str(target)):
            with patch("gui.program_export.messagebox.askyesno", return_value=False):
                self.assertIsNone(export_program(app, tour_code="T1"))
            self.assertEqual(target.read_text("utf8"), "old")
            with patch("gui.program_export.messagebox.askyesno", return_value=True):
                export_program(app, departure_code="D1")
        self.assertIn("Mã đợt D1", target.read_text("utf8"))

    def test_actual_widgets_export_selected_tour_and_departure(self):
        window = create_window()
        self.addCleanup(window.destroy)
        window.geometry("940x600")
        app = SimpleNamespace(root=window, service=self.service, session=self.session,
                              guard=lambda action: action())
        itinerary = ItineraryView(window, app)
        itinerary.pack(fill="both", expand=True)
        itinerary.select_tour("T1")
        target = self.store.path.with_name("tour-gui.html")
        with patch("gui.program_export.filedialog.asksaveasfilename", return_value=str(target)):
            itinerary.export_button.invoke()
        self.assertIn("Mã Tour T1", target.read_text("utf8"))
        itinerary.destroy()
        departures = DepartureView(window, app)
        departures.pack(fill="both", expand=True)
        departures.open_departure("D1")
        def descendants(widget):
            for child in widget.winfo_children():
                yield child
                yield from descendants(child)
        export_button = next(child for child in descendants(departures.detail_panel)
                             if child.winfo_class() == "TButton" and child.cget("text") == "Xuất chương trình")
        target = self.store.path.with_name("departure-gui.html")
        with patch("gui.program_export.filedialog.asksaveasfilename", return_value=str(target)):
            export_button.invoke()
        self.assertIn("Mã đợt D1", target.read_text("utf8"))
