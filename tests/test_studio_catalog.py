"""Task shortcuts in the rebuilt catalogue must use a current departure."""
from datetime import timedelta
from tkinter import ttk
from unittest.mock import Mock
import unittest

from gui.catalog import TourView, ItineraryView
from tests import test_catalog_navigation_ux as fixtures


def descendants(parent):
    for child in parent.winfo_children():
        yield child
        yield from descendants(child)


class StudioCatalogTests(unittest.TestCase):
    setUp = fixtures.CatalogNavigationTests.setUp

    def test_overview_books_the_first_available_departure_without_writing(self):
        service = self.app.service
        when = (service.now() + timedelta(days=2)).replace(hour=8, minute=0, second=0, microsecond=0)
        service.create_departure("EARLY", "T-HUE", when.isoformat(), 10)
        service.set_departure_open("EARLY", True)
        before = self.store.path.read_bytes()
        self.app.show_booking = Mock()
        view = TourView(self.root, self.app)
        view.pack(fill="both", expand=True)
        view.select_tour("T-HUE")
        self.root.update()
        overview = self.root.nametowidget(view.sections.tabs()[0])
        texts = [str(w.cget("text")) for w in descendants(overview) if "text" in w.keys()]
        self.assertTrue(any("EARLY" in t for t in texts))
        action = next(w for w in descendants(overview)
                      if isinstance(w, ttk.Button) and w.cget("text") == "Đăng ký khách")
        action.invoke()
        self.app.show_booking.assert_called_once_with("EARLY")
        service.set_departure_open("EARLY", False)
        view.refresh()
        self.root.update()
        overview = self.root.nametowidget(view.sections.tabs()[0])
        action = next(w for w in descendants(overview)
                      if isinstance(w, ttk.Button) and w.cget("text") == "Đăng ký khách")
        action.invoke()
        self.assertEqual(self.app.show_booking.call_args.args, ("HUE01",))
        self.assertEqual(self.app.show_booking.call_count, 2)
        self.assertEqual(service.list_bookings(), [])
        # Apart from explicitly closing the test departure, viewing/book routing does not write.
        latest = self.store.path.read_bytes()
        view.refresh()
        self.assertEqual(self.store.path.read_bytes(), latest)
        self.assertNotEqual(before, latest)

    def test_day_summary_tracks_the_selected_day_without_changing_the_program(self):
        view = ItineraryView(self.root, self.app)
        view.pack(fill="both", expand=True)
        view.select_tour("T-HUE")
        self.root.update()
        self.assertIn("08:00", view.day_span.cget("text"))
        view.select_day(2)
        self.root.update()
        self.assertIn("08:30", view.day_span.cget("text"))
        self.assertNotIn("08:00", view.day_span.cget("text"))
        self.assertEqual(self.store.path.read_bytes(), self.original)
