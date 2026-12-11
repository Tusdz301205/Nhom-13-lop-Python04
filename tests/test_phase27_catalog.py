"""Two editors of the same Tour must reconcile their changes before saving."""
import unittest
from unittest.mock import patch
from auth import Session
from gui.app import MainWindow
from tests import test_phase2_departures as departures
from tests.tk_workspace import create_window
from service import TourService
from storage import JsonStore


class TourRevisionTests(unittest.TestCase):
    setUp = departures.DepartureTests.setUp

    def test_editor_shows_stale_tour_then_shell_refreshes_current_view(self):
        session = Session(self.store.path.with_name("accounts.json"))
        session.setup_admin("admin", "test-editor-27")
        session.login("admin", "test-editor-27")
        window = create_window()
        self.addCleanup(window.destroy)
        app = MainWindow(window, TourService(self.store, session, self.service.now), session)
        app.home()
        catalog = app.show("Quản lý Tour")
        changed = self.service.list_tours()[0]
        changed["name"] = "Tour mới"
        self.service.save_tour(**changed)
        app.refresh()
        self.assertEqual(catalog.records["T1"]["name"], "Tour mới")
        itinerary = app.show("Lịch trình")
        itinerary.select_tour("T1")
        itinerary.table.tree.selection_set("0-0")
        editor = itinerary.activity(True)
        editor.entries["description"].insert("end", " (đã sửa)")
        with patch("gui.catalog.messagebox.askyesno", return_value=False):
            self.assertFalse(app.may_leave())
        changed = self.service.list_tours()[0]
        changed["price_bands"][1]["price"] = 731
        self.service.save_tour(**changed)
        editor.save_button.invoke()
        self.assertIn("tải lại", editor.error.cget("text"))
        self.assertTrue(editor.winfo_exists())
        with patch("gui.catalog.messagebox.askyesno", return_value=True):
            app.refresh()
        self.assertIsNone(itinerary.editor)
        self.assertEqual(itinerary.record["price_bands"][1]["price"], 731)
        self.assertTrue(app.may_leave())

    def test_stale_itinerary_cannot_overwrite_current_fare_or_locked_snapshot(self):
        self.service.book("B", "D1", self.contact, self.people)
        other = TourService(JsonStore(self.store.path), self.session, self.service.now)
        first = self.service.list_tours()[0]
        second = other.list_tours()[0]
        first["price_bands"][1]["price"] = 731
        self.service.save_tour(**first)
        second["itinerary"][0]["activities"][0]["description"] = "Lịch mới"
        before = self.store.path.read_bytes(), self.store.backup_path.read_bytes()
        with self.assertRaisesRegex(ValueError, "tải lại"):
            other.save_tour(**second)
        self.assertEqual(before, (self.store.path.read_bytes(), self.store.backup_path.read_bytes()))
        refreshed = other.list_tours()[0]
        refreshed["itinerary"] = second["itinerary"]
        other.save_tour(**refreshed)
        state = self.store.read()
        self.assertEqual(state["tours"]["T1"]["price_bands"][1]["price"], 731)
        self.assertEqual(state["tours"]["T1"]["itinerary"], second["itinerary"])
        self.assertEqual(state["departures"]["D1"]["snapshot"]["price_bands"][1]["price"], 100)

    def test_missing_revision_and_deleted_tour(self):
        draft = self.service.create_tour(**dict(self.tour, code="NEW"))
        missing = draft.copy()
        missing.pop("expected_revision")
        with self.assertRaisesRegex(ValueError, "tải lại"):
            self.service.save_tour(**missing)
        self.service.delete_tour("NEW")
        with self.assertRaisesRegex(ValueError, "tải lại"):
            self.service.save_tour(**draft)
        self.assertNotIn("NEW", self.store.read()["tours"])
