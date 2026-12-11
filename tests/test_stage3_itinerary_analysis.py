"""Phân tích chỉ đọc, áp dụng ngày đã chọn và bảo vệ snapshot/revision."""
from copy import deepcopy
import unittest
from unittest.mock import patch

from services.itinerary_analysis import analyze_day, ITINERARY_REVIEW_RULES
from storage import StorageError
from tests import test_phase2_departures as baseline
from tests import test_stage3_gui as views


def activity(start, end, place):
    return dict(start=start, end=end, place=place, description="Tham quan " + place)


class ItineraryAnalysisTests(unittest.TestCase):
    setUp = baseline.DepartureTests.setUp

    def unordered_tour(self):
        tour = self.service.list_tours()[0]
        tour["itinerary"][0]["activities"] = [
            activity("14:00", "15:00", "C"),
            activity("08:00", "09:00", "A"),
            activity("10:00", "11:00", "B"),
        ]
        return self.service.save_tour(**tour)

    def test_read_only_proposal_and_apply_keep_prices_snapshot_and_order(self):
        self.service.book("B", "D1", self.contact, self.people)
        tour = self.unordered_tour()
        state = self.store.read()
        before = self.store.path.read_bytes(), self.store.backup_path.read_bytes()
        result = self.service.analyze_itinerary("T1", 1, tour["expected_revision"])
        self.assertTrue(result["can_apply"])
        self.assertEqual([row["place"] for row in result["after"]], ["A", "B", "C"])
        self.assertIn("chưa có tọa độ", result["route_note"])
        self.assertEqual(before, (self.store.path.read_bytes(), self.store.backup_path.read_bytes()))
        saved = self.service.apply_itinerary_order("T1", 1, result["expected_revision"])
        updated = self.store.read()
        self.assertEqual(saved["itinerary"][0]["activities"], result["after"])
        self.assertEqual(updated["departures"], state["departures"])
        self.assertEqual(updated["bookings"], state["bookings"])
        self.assertEqual(saved["price_bands"], state["tours"]["T1"]["price_bands"])

    def test_stale_apply_and_permission_preserve_main_and_backup(self):
        tour = self.unordered_tour()
        revision = tour["expected_revision"]
        tour["name"] = "Admin khác vừa sửa"
        self.service.save_tour(**tour)
        before = self.store.path.read_bytes(), self.store.backup_path.read_bytes()
        with self.assertRaisesRegex(ValueError, "tải lại"):
            self.service.apply_itinerary_order("T1", 1, revision)
        with self.assertRaisesRegex(ValueError, "tải lại"):
            self.service.analyze_itinerary("T1", 1, revision)
        self.session.role = "User"
        with self.assertRaises(PermissionError):
            self.service.analyze_itinerary("T1", 1, revision)
        with self.assertRaises(PermissionError):
            self.service.apply_itinerary_order("T1", 1, revision)
        self.assertEqual(before, (self.store.path.read_bytes(), self.store.backup_path.read_bytes()))

    def test_failed_write_and_already_sorted_leave_file_unchanged(self):
        tour = self.unordered_tour()
        before = self.store.path.read_bytes(), self.store.backup_path.read_bytes()
        with patch("storage.os.replace", side_effect=OSError("disk full")), self.assertRaises(StorageError):
            self.service.apply_itinerary_order("T1", 1, tour["expected_revision"])
        self.assertEqual(before, (self.store.path.read_bytes(), self.store.backup_path.read_bytes()))
        saved = self.service.apply_itinerary_order("T1", 1, tour["expected_revision"])
        before = self.store.path.read_bytes()
        with self.assertRaisesRegex(ValueError, "đã theo giờ"):
            self.service.apply_itinerary_order("T1", 1, saved["expected_revision"])
        self.assertEqual(before, self.store.path.read_bytes())

    def test_invalid_overlap_and_missing_day_have_no_safe_proposal(self):
        tour = self.unordered_tour()
        cases = [
            [activity("10:00", "09:00", "Ngược giờ")],
            [activity("bad", "12:00", "Sai định dạng")],
            [activity("08:00", "10:00", "A"), activity("09:00", "11:00", "B")],
            [],
        ]
        for people in cases:
            with self.subTest(activities=people):
                tour["itinerary"][0]["activities"] = people
                result = analyze_day(tour, 1)
                self.assertFalse(result["can_apply"])
                self.assertTrue(result["warnings"])
                self.assertEqual(result["after"], people)
        self.assertFalse(analyze_day(tour, 2)["can_apply"])
        self.assertIn("chưa có dữ liệu", analyze_day(tour, 2)["warnings"][0])

    def test_gap_density_and_five_activity_example(self):
        tour = deepcopy(self.tour)
        rows = [activity("18:00", "19:00", "E"), activity("08:00", "09:00", "A"),
                activity("09:05", "10:00", "B"), activity("14:00", "15:00", "C"),
                activity("16:00", "17:00", "D")]
        tour["itinerary"][0]["activities"] = rows
        before = deepcopy(tour)
        result = analyze_day(tour, 1)
        self.assertEqual([row["place"] for row in result["after"]], list("ABCDE"))
        self.assertTrue(any("5 phút" in text for text in result["warnings"]))
        self.assertTrue(any("240 phút" in text for text in result["warnings"]))
        self.assertEqual(before, tour)
        with patch.dict(ITINERARY_REVIEW_RULES, max_activities=4):
            self.assertTrue(any("5 hoạt động" in text for text in analyze_day(tour, 1)["warnings"]))
        tour["itinerary"][0]["activities"] = [rows[1]]
        one = analyze_day(tour, 1)
        self.assertFalse(one["can_apply"])
        self.assertEqual(one["summary"], "Thứ tự hiện tại đã theo giờ.")


class ItineraryAnalysisGuiTests(unittest.TestCase):
    setUp = views.AdvancedViewTests.setUp

    def test_selected_day_preview_cancel_then_confirm_at_small_window(self):
        tour = next(row for row in self.service.list_tours() if row["code"] == "T-HUE")
        tour["itinerary"][1]["activities"] = [activity("14:00", "15:00", "Chiều"),
                                               activity("08:00", "09:00", "Sáng")]
        self.service.save_tour(**tour)
        self.root.geometry("940x600")
        view = self.app.show("Lịch trình")
        view.select_tour("T-HUE")
        view.day_tabs.select(1)
        self.root.update()
        before = self.service.store.path.read_bytes()
        dialog = view.analyze_itinerary()
        self.root.update()
        self.assertEqual(dialog.analysis["day"], 2)
        self.assertEqual(before, self.service.store.path.read_bytes())
        with patch("gui.itinerary_analysis.messagebox.askyesno", return_value=False):
            dialog.save_button.invoke()
        self.assertTrue(dialog.winfo_exists())
        self.assertEqual(before, self.service.store.path.read_bytes())
        with patch("gui.itinerary_analysis.messagebox.askyesno", return_value=True):
            dialog.save_button.invoke()
        self.root.update()
        self.assertFalse(dialog.winfo_exists())
        saved = next(row for row in self.service.list_tours() if row["code"] == "T-HUE")
        self.assertEqual([row["place"] for row in saved["itinerary"][1]["activities"]], ["Sáng", "Chiều"])
        self.assertEqual(view.days.get(), "2")

    def test_gui_keeps_preview_on_concurrent_tour_change(self):
        tour = self.service.list_tours()[0]
        tour["itinerary"][0]["activities"] = [activity("14:00", "15:00", "B"),
                                               activity("08:00", "09:00", "A")]
        self.service.save_tour(**tour)
        view = self.app.show("Lịch trình")
        view.select_tour(tour["code"])
        dialog = view.analyze_itinerary()
        latest = next(row for row in self.service.list_tours() if row["code"] == tour["code"])
        latest["name"] = "Tên mới"
        self.service.save_tour(**latest)
        with patch("gui.itinerary_analysis.messagebox.askyesno", return_value=True):
            dialog.save_button.invoke()
        self.root.update()
        self.assertTrue(dialog.winfo_exists())
        self.assertIn("tải lại", dialog.error.cget("text"))
        dialog.destroy()
