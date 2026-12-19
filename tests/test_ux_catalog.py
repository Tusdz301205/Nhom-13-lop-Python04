"""Tra hồ sơ Tour phải giữ bộ lọc, tab và đúng đợt đã chọn."""
import unittest
from unittest.mock import Mock, patch

from gui.catalog import TourView
from tests import test_catalog_navigation_ux as fixtures


class TourWorkspaceTests(unittest.TestCase):
    setUp = fixtures.CatalogNavigationTests.setUp

    def test_compare_itinerary_stays_in_table_and_back_keeps_day(self):
        from gui.catalog import ItineraryView
        view = ItineraryView(self.root, self.app)
        view.pack(fill="both", expand=True)
        self.root.update()
        view.toggle_view()
        view.compare_rows.set(True)
        self.root.update()
        key = view.table.tree.get_children()[-1]
        view.table.tree.selection_set(key)
        self.root.update()
        self.assertTrue(view.detail_table.winfo_ismapped())
        self.assertIn(view.table.tree.set(key, "place"), view.row_preview.cget("text"))
        self.assertIsNone(view.editor)
        state = view.navigation_state()
        view.destroy()
        other = ItineraryView(self.root, self.app)
        other.pack(fill="both", expand=True)
        other.restore_navigation(state)
        self.root.update()
        self.assertEqual(other.navigation_state(), state)
        self.assertEqual(self.store.path.read_bytes(), self.original)

    def view(self):
        view = TourView(self.root, self.app)
        view.pack(fill="both", expand=True)
        self.root.update()
        return view

    def test_price_tab_survives_filtering_and_selecting(self):
        view = self.view()
        self.root.geometry("700x600")
        self.root.update()
        self.assertTrue(view.explore_menu.master.winfo_ismapped())
        self.assertTrue(view.import_button.winfo_ismapped())
        self.assertGreaterEqual(view.explore_menu.master.winfo_width(), view.explore_menu.master.winfo_reqwidth())
        view.sections.select(2)
        self.root.update()
        view.query.search_variable.set("Huế")
        self.root.update()
        self.assertEqual(view.sections.tab(view.sections.select(), "text"), "Giá & Dịch vụ")
        view.query.clear_search()
        code = next(iter(view.tour_list.rows))
        view.select_tour(code)
        self.root.update()
        self.assertEqual(view.sections.tab(view.sections.select(), "text"), "Giá & Dịch vụ")
        self.assertEqual(self.store.path.read_bytes(), self.original)

    def test_restoring_view_preserves_filter_tab_and_selection(self):
        view = self.view()
        view.query.search_variable.set("Huế")
        view.sections.select(3)
        view.detail_open = True
        self.root.update()
        state = view.navigation_state()
        view.destroy()
        restored = self.view()
        restored.restore_navigation(state)
        self.root.update()
        self.assertEqual(restored.query.get(), "Huế")
        self.assertEqual(restored.selected_code, state["code"])
        self.assertEqual(restored.sections.tab(restored.sections.select(), "text"), "Đợt khởi hành")
        self.assertTrue(restored.detail_open)
        state["code"] = "DOES-NOT-EXIST"
        restored.restore_navigation(state)
        self.assertEqual(restored.query.get(), "Huế")
        self.assertIn(restored.selected_code, restored.tour_list.rows)
        self.assertEqual(self.store.path.read_bytes(), self.original)

    def test_exact_departure_and_stale_booking_are_checked(self):
        view = self.view()
        target = Mock()
        self.app.show = Mock(return_value=target)
        self.app.show_booking = Mock()
        row = self.app.service.available_departures()[0]
        view.open_departure(row["code"])
        self.app.show.assert_called_once_with("Đợt khởi hành")
        target.open_departure.assert_called_once_with(row["code"])
        view.book_departure(row["code"])
        self.app.show_booking.assert_called_once_with(row["code"])
        with patch.object(self.app.service, "available_departures", return_value=[]):
            with self.assertRaisesRegex(ValueError, "không còn nhận"):
                view.book_departure(row["code"])
        self.assertEqual(self.app.show_booking.call_count, 1)
        with patch.object(self.app.service, "search", return_value=[]):
            with self.assertRaisesRegex(ValueError, "không còn trong"):
                view.open_departure(row["code"])
        self.app.show.assert_called_once()
        self.assertEqual(self.store.path.read_bytes(), self.original)
