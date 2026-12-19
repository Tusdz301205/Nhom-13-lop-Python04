"""Integration checks for contextual tour and itinerary editing."""
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from tests.tk_workspace import create_window
from auth import Session
from demo import load_demo
from gui.catalog import TourView, ItineraryView
from gui.design import install_theme
from storage import JsonStore
from service import TourService


class CatalogWorkspaceTests(unittest.TestCase):
    def test_list_refresh_reuses_cards_and_preserves_selection(self):
        from gui.record_list import RecordList
        root = create_window()
        self.addCleanup(root.destroy)
        install_theme(root)
        events = []
        photos = {"A": "HN-HTTL", "B": "HN-HTTL", "C": "PQ-NAM"}
        view = RecordList(root, lambda: events.append(view.selected()), photo_for=photos.get)
        view.pack()
        view.fill([("A", "First", "", ""), ("B", "Second", "", "")])
        a, b = view.cards.values()
        old_image = a.thumbnail._travel_photo
        photos["A"] = "PQ-NAM"
        events.clear()
        view.fill([("B", "Second", "", ""), ("C", "New", "", ""), ("A", "Edited", "", "")])
        root.update()
        self.assertEqual(events, ["A"])
        self.assertEqual(view.body.pack_slaves(), [b, view.cards["C"], a])
        self.assertEqual(a.text_labels[0].cget("text"), "Edited")
        self.assertIsNot(a.thumbnail._travel_photo, old_image)
        view.fill([("B", "Second", "", "")])
        self.assertIs(view.cards["B"], b)
        self.assertEqual(view.selected(), "B")
        self.assertFalse(a.winfo_exists())
        view.fill([])
        view.fill([])
        self.assertEqual(len(view.body.winfo_children()), 1)

    def test_compact_table_resize_and_keyboard_open_the_full_activity(self):
        from copy import deepcopy
        record = {
            "code": "QA", "name": "Tour kiểm thử", "days": 1,
            "itinerary": [{"day": 1, "activities": [
                {"start": "08:00", "end": "09:00", "place": "Điểm một", "description": "Đầu ngày"},
                {"start": "10:00", "end": "11:00", "place": "Điểm hai",
                 "description": "Nội dung đầy đủ để đối chiếu với bảng hẹp. " * 5},
            ]}],
        }
        root = create_window()
        self.addCleanup(root.destroy)
        install_theme(root)
        errors = []
        # Callback Tkinter mặc định chỉ ghi stderr, không khiến unittest thất bại.
        with patch.object(root._root(), "report_callback_exception",
                          side_effect=lambda exc, value, tb: errors.append(str(value))):
            root.geometry("1100x700")
            app = SimpleNamespace(root=root, session=SimpleNamespace(role="User"),
                                  service=SimpleNamespace(list_tours=lambda: [deepcopy(record)], search=lambda: []))
            view = ItineraryView(root, app)
            view.pack(fill="both", expand=True)
            root.update()
            self.assertFalse(view.compact)
            view.mode_button.invoke()
            root.update()
            root.geometry("760x600")
            root.update()
            self.assertTrue(view.compact)
            self.assertTrue(view.table.tree.winfo_ismapped())
            self.assertFalse(view.view_button.winfo_manager())
            self.assertEqual(errors, [])
            tree = view.table.tree
            tree.focus_force()
            tree.focus("0-0")
            root.update()
            tree.event_generate("<Down>")
            root.update()
            self.assertEqual(view.selected_activity, "0-1")
            self.assertTrue(view.activity_detail.winfo_ismapped())
            self.assertTrue(view.view_button.winfo_ismapped())
            texts = [w.cget("text") for w in view.activity_detail.winfo_children()]
            self.assertIn(record["itinerary"][0]["activities"][1]["description"], texts)
            self.assertEqual(errors, [])


    def test_inline_edits_and_day_timeline(self):
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder)
            load_demo(directory)
            session = Session(directory / "accounts.json")
            session.setup_admin("CatalogAdmin", "long-password")
            session.login("CatalogAdmin", "long-password")
            service = TourService(JsonStore(directory / "tours.json"), session)
            root = create_window()
            install_theme(root)
            app = SimpleNamespace(root=root, session=session, service=service, guard=lambda fn: fn())
            try:
                view = TourView(root, app)
                view.pack(fill="both", expand=True)
                root.update()
                view.select_tour("T-HUE")
                view.query.insert(0, "Hai ngày khám phá Huế")
                card = view.tour_list.cards["T-HUE"]
                sections = view.sections
                view.refresh()
                self.assertIs(view.sections, sections)
                editor = view.edit(True)
                self.assertEqual(len([w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]), 0)
                editor.entries["name"].delete(0, "end")
                editor.entries["name"].insert(0, "Huế qua các di sản")
                with patch("gui.catalog.messagebox.askyesno", return_value=False):
                    self.assertFalse(view.can_leave())
                with patch.object(view, "show_detail", wraps=view.show_detail) as show:
                    editor.save_button.invoke()
                    show.assert_called_once()
                root.update()
                self.assertIs(view.tour_list.cards["T-HUE"], card)
                self.assertEqual(card.text_labels[0].cget("text"), "Huế qua các di sản")
                self.assertIsNone(view.editor)
                self.assertEqual(service.list_tours()[0]["name"], "Huế qua các di sản")
                self.assertEqual(view.selected_code, "T-HUE")
                self.assertEqual(view.query.get(), "")
                view.destroy()
                itinerary = ItineraryView(root, app)
                itinerary.pack(fill="both", expand=True)
                itinerary.select_tour("T-HUE")
                root.update()
                self.assertEqual(len(itinerary.table.tree.get_children()), 2)
                self.assertEqual(len(itinerary.activity_cards), 1)
                itinerary.days.set("2")
                itinerary.render_timeline()
                self.assertIn("Ngày 2", itinerary.day_heading.cget("text"))
                itinerary.table.tree.selection_set("0-0")
                editor = itinerary.activity(True)
                editor.entries["end"].delete(0, "end")
                editor.entries["end"].insert(0, "01:00")
                editor.save_button.invoke()
                self.assertTrue(editor.error.cget("text"))
                self.assertTrue(editor.winfo_exists())
                editor.entries["end"].delete(0, "end")
                editor.entries["end"].insert(0, "09:00")
                editor.save_button.invoke()
                self.assertIsNone(itinerary.editor)
                session.logout()
                session.login("CatalogAdmin", "long-password")
                self.assertEqual(service.store.read()["tours"]["T-HUE"]["itinerary"][0]["activities"][0]["end"], "09:00")
                itinerary.destroy()
                session.create_user("NhanVien", "long-password")
                session.logout()
                session.login("NhanVien", "long-password")
                user_view = TourView(root, app)
                user_view.pack(fill="both", expand=True)
                user_view.select_tour("T-HUE")
                self.assertEqual(user_view.selected_code, "T-HUE")
                self.assertEqual(len(user_view.sections.tabs()), 4)
                self.assertEqual(user_view.sections.tab(0, "text"), "Tổng quan")
            finally:
                root.destroy()
                root.update_idletasks()



    def test_published_tours_filter_select_and_switch_detail(self):
        from published_catalog import open_tour_store
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder)
            session = Session(directory / "accounts.json")
            session.setup_admin("TourAdmin", "long-password")
            session.login("TourAdmin", "long-password")
            service = TourService(open_tour_store(directory), session)
            original = service.store.read()
            root = create_window()
            install_theme(root)
            app = SimpleNamespace(root=root, session=session, service=service, guard=lambda fn: fn())
            try:
                view = TourView(root, app)
                view.pack(fill="both", expand=True)
                root.update()
                self.assertEqual(len(view.tour_list.rows), len(original["tours"]))
                for size in ("1280x820", "1024x700", "940x600"):
                    root.geometry(size)
                    view.select_tour("PN-GT2")
                    root.update()
                    self.assertEqual(view.selected_code, "PN-GT2")
                    card = view.tour_list.cards["PN-GT2"]
                    canvas = view.tour_list.canvas
                    self.assertLess(card.winfo_y(), canvas.canvasy(0) + canvas.winfo_height())
                    self.assertGreater(card.winfo_y() + card.winfo_height(), canvas.canvasy(0))
                    self.assertEqual(len(view.sections.tabs()), 4)
                    view.sections.select(1)
                    root.update()
                    panel = root.nametowidget(view.sections.tabs()[1])
                    places = " ".join(w.cget("text") for w in panel.winfo_children()
                                      if isinstance(w, tk.ttk.Label))
                    self.assertIn("Ngày 2", places)
                view.query.insert(0, "HN-XB2T")
                view.refresh()
                root.update()
                self.assertEqual(list(view.tour_list.rows), ["HN-XB2T"])
                self.assertEqual(view.selected_code, "HN-XB2T")
                view.query.delete(0, "end")
                view.query.insert(0, "không có tour trùng tên này")
                view.refresh()
                root.update()
                self.assertIsNone(view.selected_code)
                self.assertEqual(view.tour_list.rows, {})
                view.query.delete(0, "end")
                view.refresh()
                root.update()
                codes = list(view.tour_list.rows)
                target = codes[1]
                card_title = view.tour_list.cards[target].winfo_children()[0]
                card_title.event_generate("<Button-1>")
                root.update()
                self.assertEqual(view.selected_code, target)
                view.tour_list.canvas.focus_force()
                root.update()
                view.tour_list.canvas.event_generate("<Down>")
                root.update()
                self.assertEqual(view.selected_code, codes[2])
                self.assertEqual(service.store.read(), original)
            finally:
                root.destroy()
                root.update_idletasks()


    def test_day_tabs_guard_adjacent_editor_and_day_only_route(self):
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder)
            load_demo(directory)
            session = Session(directory / "accounts.json")
            session.setup_admin("TimelineAdmin", "long-password")
            session.login("TimelineAdmin", "long-password")
            service = TourService(JsonStore(directory / "tours.json"), session)
            original = service.store.read()
            root = create_window()
            install_theme(root)
            root.geometry("940x600")
            app = SimpleNamespace(root=root, session=session, service=service, guard=lambda fn: fn())
            try:
                view = ItineraryView(root, app)
                view.pack(fill="both", expand=True)
                view.select_tour("T-HUE")
                view.select_day(2)
                root.update()
                editor = view.select_activity("1-0")
                root.update()
                self.assertTrue(view.timeline.winfo_ismapped())
                self.assertTrue(editor.winfo_ismapped())
                editor.entries["description"].insert("end", " bản nháp")
                self.assertIs(view.select_activity("1-0"), editor)
                with patch("gui.catalog.messagebox.askyesno", return_value=False):
                    view.select_day(1)
                    root.update()
                self.assertEqual(view.days.get(), "2")
                self.assertIs(view.editor, editor)
                self.assertTrue(editor.entries["description"].get().endswith("bản nháp"))
                with patch("gui.catalog.messagebox.askyesno", return_value=True):
                    view.select_day(1)
                root.update()
                self.assertIsNone(view.editor)
                self.assertEqual(view.day_tabs.index(view.day_tabs.select()), 0)
                actual = [view.canvas.itemcget(item, "text") for item in view.canvas.find_withtag("route_place")]
                expected = [item["place"] for item in original["tours"]["T-HUE"]["itinerary"][0]["activities"]]
                self.assertEqual(actual, expected)
                editor = view.select_activity("0-0")
                editor.entries["place"].insert("end", " bỏ")
                with patch("gui.catalog.messagebox.askyesno", return_value=True):
                    view.cancel_activity()
                self.assertIsNone(view.editor)
                self.assertEqual(service.store.read(), original)
                view.toggle_view()
                root.update()
                self.assertTrue(view.table.tree.winfo_ismapped())
                view.table.tree.selection_set("1-0")
                view.table.tree.event_generate("<<TreeviewSelect>>")
                root.update()
                self.assertTrue(view.timeline.winfo_ismapped())
                self.assertEqual(view.days.get(), "2")
                self.assertIsNotNone(view.editor)
            finally:
                root.destroy()
                root.update_idletasks()


    def test_overlap_warning_save_and_locked_departure_snapshot(self):
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder)
            load_demo(directory)
            session = Session(directory / "accounts.json")
            session.setup_admin("ScheduleAdmin", "long-password")
            session.login("ScheduleAdmin", "long-password")
            service = TourService(JsonStore(directory / "tours.json"), session)
            service.book("SNAPSHOT", "HUE01",
                         dict(name="Nguyen Van A", email="a@example.com", phone="0901234567"),
                         [dict(name="Nguyen Van A", birth_date="1990-01-01")], [])
            original = service.store.read()
            root = create_window()
            install_theme(root)
            root.geometry("1280x820")
            app = SimpleNamespace(root=root, session=session, service=service, guard=lambda fn: fn())
            try:
                view = ItineraryView(root, app)
                view.pack(fill="both", expand=True)
                view.select_tour("T-HUE")
                self.assertIn("1 đợt giữ bản chốt", view.tour_facts.cget("text"))
                editor = view.activity(False)
                for key, value in dict(start="09:00", end="10:00", place="Điểm mới", description="Tham quan").items():
                    editor.entries[key].delete(0, "end")
                    editor.entries[key].insert(0, value)
                editor.check_times()
                self.assertIn("trùng", editor.time_warning.cget("text"))
                editor.save_button.invoke()
                self.assertIs(view.editor, editor)
                self.assertIn("trùng", editor.error.cget("text"))
                self.assertEqual(service.store.read(), original)
                for key, value in dict(start="13:00", end="14:00").items():
                    editor.entries[key].delete(0, "end")
                    editor.entries[key].insert(0, value)
                editor.check_times()
                self.assertEqual(editor.time_warning.cget("text"), "")
                editor.save_button.invoke()
                self.assertIsNone(view.editor)
                saved = service.store.read()
                self.assertEqual(len(saved["tours"]["T-HUE"]["itinerary"][0]["activities"]), 2)
                self.assertEqual(saved["departures"], original["departures"])
                self.assertEqual(saved["bookings"], original["bookings"])
            finally:
                root.destroy()
                root.update_idletasks()


    def test_compact_arrows_browse_then_enter_opens_detail(self):
        from published_catalog import open_tour_store
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder)
            session = Session(directory / "accounts.json")
            session.setup_admin("KeyboardAdmin", "long-password")
            session.login("KeyboardAdmin", "long-password")
            service = TourService(open_tour_store(directory), session)
            root = create_window()
            install_theme(root)
            app = SimpleNamespace(root=root, session=session, service=service, guard=lambda fn: fn())
            try:
                root.geometry("780x600")
                view = TourView(root, app)
                view.pack(fill="both", expand=True)
                root.update()
                self.assertTrue(view.compact)
                view.detail_open = False
                view.arrange_panels()
                root.update()
                canvas = view.tour_list.canvas
                canvas.focus_force()
                root.update()
                keys = list(view.tour_list.rows)
                view.tour_list.select(keys[0])
                for key in keys[1:3]:
                    canvas.event_generate("<Down>")
                    root.update()
                    self.assertEqual(view.selected_code, key)
                    self.assertFalse(view.detail_open)
                    self.assertTrue(canvas.winfo_ismapped())
                canvas.event_generate("<Return>")
                root.update()
                self.assertTrue(view.detail_open)
                self.assertTrue(view.detail.winfo_ismapped())
                self.assertEqual(view.selected_code, keys[2])
                view.toggle_panel()
                root.update()
                self.assertTrue(canvas.winfo_ismapped())
                self.assertEqual(view.selected_code, keys[2])
            finally:
                root.destroy()
                root.update_idletasks()
