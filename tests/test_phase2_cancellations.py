"""Cancellation policy and manual passenger reduction acceptance cases."""

from copy import deepcopy
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from service import TourService
from services.base import BookingConflict
from storage import JsonStore
from tests import test_service as baseline


class CancellationPolicyTests(unittest.TestCase):
    def setUp(self):
        baseline.ServiceTests.setUp(self)
        folder = TemporaryDirectory(prefix="phase2-cancellations-")
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "tours.json"
        initial = self.store.read()
        self.store = JsonStore(self.path)
        self.store.update(lambda state: state.update(initial))
        self.service = TourService(self.store, self.session, self.service.now)
        self.service.update_capacity("D1", 10)
        self.people = [dict(name=f"Passenger {index}", birth_date="2000-01-01")
                       for index in range(5)]
        self.departure_time = datetime(2027, 1, 1, 8)
        self.session.username = "admin-operator"

    def book(self):
        return self.service.book("B1", "D1", self.contact, self.people, ["S1", "S2"])

    def current(self):
        return self.store.read()["bookings"]["B1"]

    def test_expiry_is_idempotent_and_never_releases_seats(self):
        self.book()
        self.service.request_cancel("B1", "Bận", 1)
        self.service.set_cancel_policy(True, 0)
        self.assertEqual(self.service.list_bookings()[0]["status"], "confirmed")
        self.service.now = lambda: self.departure_time
        current = self.service.list_bookings()[0]
        self.assertIsNone(current["cancel_request"])
        self.assertEqual(current["history"][-1]["action"], "cancel_expired")
        self.assertEqual(current["history"][-1]["actor"], "SYSTEM")
        self.assertEqual(current["version"], 3)
        self.assertEqual(self.service.list_bookings()[0], current)
        self.assertEqual(self.service.statistics()[0]["revenue"], 570)
        self.assertEqual(self.service.search()[0]["remaining"], 5)
        with self.assertRaises(ValueError):
            self.service.resolve_cancel("B1", True, "Muộn", 3)

    def test_changed_identity_is_not_reduced(self):
        self.book()
        self.service.request_reduction("B1", [0], "Bận", 1)
        self.store.update(lambda state: state["bookings"]["B1"]["passengers"][0].update(passenger_id="changed"))
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            self.service.resolve_reduction("B1", True, "Duyệt", 2)
        self.assertEqual(before, self.path.read_bytes())
        self.service.resolve_reduction("B1", False, "Dữ liệu đã thay đổi", 2)
        self.assertEqual(len(self.current()["passengers"]), 5)

    def test_direct_cancellation_closes_pending_request_once(self):
        self.book()
        self.service.request_cancel("B1", "Bận", 1)
        self.service.direct_cancel("B1", "Đã xác minh", 2)
        self.assertIsNone(self.current()["cancel_request"])
        self.assertEqual(self.current()["history"][-1]["request"], "Bận")
        with self.assertRaises(ValueError):
            self.service.direct_cancel("B1", "Trùng", 3)
        self.assertEqual(self.current()["version"], 3)
        self.assertEqual(self.service.statistics()[0]["revenue"], 0)

    def test_policy_persists_and_only_admin_can_change_it(self):
        self.service.set_cancel_policy(True, 24)
        reopened = TourService(JsonStore(self.path), self.session, self.service.now)
        self.assertEqual(reopened.get_cancel_policy(), {"enabled": True, "hours": 24})
        self.session.role = "User"
        with self.assertRaises(PermissionError):
            reopened.set_cancel_policy(False, 12)
        self.assertEqual(reopened.get_cancel_policy(), {"enabled": True, "hours": 24})

    def test_whole_cancel_at_exact_threshold_is_automatically_approved(self):
        self.book()
        self.service.set_cancel_policy(True, 24)
        self.service.now = lambda: self.departure_time - timedelta(hours=24)
        self.session.role = "User"
        result = self.service.request_cancel("B1", "Family cancelled", expected_version=1)
        self.assertEqual(result, "approved")
        self.assertEqual(self.current()["status"], "cancelled")
        self.assertIsNone(self.current()["cancel_request"])
        self.assertEqual(self.current()["version"], 2)
        self.assertEqual(self.service.search()[0]["remaining"], 10)
        self.session.role = "Admin"
        self.assertEqual(self.service.statistics()[0]["revenue"], 0)
        self.assertEqual(self.current()["history"][-1]["actor"], "SYSTEM")
        self.assertEqual(self.current()["history"][-1]["mode"], "auto")

    def test_whole_cancel_outside_threshold_is_automatically_approved(self):
        self.book()
        self.service.set_cancel_policy(True, 24)
        self.service.now = lambda: self.departure_time - timedelta(hours=24, seconds=1)
        self.assertEqual(self.service.request_cancel("B1", "Cancel", expected_version=1), "approved")

    def test_whole_cancel_inside_threshold_remains_pending_and_occupies_seats(self):
        self.book()
        self.service.set_cancel_policy(True, 24)
        self.service.now = lambda: self.departure_time - timedelta(hours=24) + timedelta(seconds=1)
        self.session.role = "User"
        self.assertEqual(self.service.request_cancel("B1", "Cancel", expected_version=1), "pending")
        self.assertEqual(self.current()["status"], "confirmed")
        self.assertIsNotNone(self.current()["cancel_request"])
        self.assertEqual(self.service.search()[0]["remaining"], 5)

    def test_disabled_automatic_policy_requires_manual_approval(self):
        self.book()
        self.service.set_cancel_policy(False, 24)
        self.assertEqual(self.service.request_cancel("B1", "Cancel", expected_version=1), "pending")
        self.service.resolve_cancel("B1", True, "Approved", expected_version=2)
        self.assertEqual(self.current()["status"], "cancelled")

    def test_cancellation_at_departure_time_is_rejected_atomically(self):
        self.book()
        self.service.set_cancel_policy(True, 24)
        self.service.now = lambda: self.departure_time
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            self.service.request_cancel("B1", "Too late", expected_version=1)
        self.assertEqual(self.path.read_bytes(), before)

    def test_admin_direct_cancel_requires_role_reason_and_current_version(self):
        self.book()
        self.session.role = "User"
        before = self.path.read_bytes()
        with self.assertRaises(PermissionError):
            self.service.direct_cancel("B1", "Admin cancellation", expected_version=1)
        self.assertEqual(self.path.read_bytes(), before)
        self.session.role = "Admin"
        with self.assertRaises(ValueError):
            self.service.direct_cancel("B1", "", expected_version=1)
        with self.assertRaises(BookingConflict):
            self.service.direct_cancel("B1", "Old copy", expected_version=0)
        self.assertEqual(self.path.read_bytes(), before)
        self.service.direct_cancel("B1", "Admin cancellation", expected_version=1)
        self.assertEqual(self.current()["status"], "cancelled")
        self.assertEqual(self.current()["version"], 2)
        self.assertTrue(self.current()["history"])

    def test_one_two_and_four_of_five_remain_manual_despite_auto_policy(self):
        self.service.set_cancel_policy(True, 24)
        for count in (1, 2, 4):
            with self.subTest(passengers=count):
                self.book()
                self.session.role = "User"
                result = self.service.request_reduction("B1", list(range(count)), "Family change", 1)
                record = self.current()
                self.assertEqual(len(record["passengers"]), 5)
                self.assertIsInstance(record["reduction_request"], dict)
                self.assertEqual(record["status"], "confirmed")
                self.assertEqual(record["version"], 2)
                self.assertEqual(record["total"], 570)
                self.assertEqual(self.service.search()[0]["remaining"], 5)
                self.session.role = "Admin"
                self.service.resolve_reduction("B1", False, "Keep passengers", 2)
                self.store.update(lambda state: state["bookings"].clear())

    def test_zero_and_all_passengers_cannot_be_partial_reduction(self):
        self.book()
        before = self.path.read_bytes()
        for indices in ([], list(range(5))):
            with self.subTest(indices=indices):
                with self.assertRaises(ValueError):
                    self.service.request_reduction("B1", indices, "Invalid partial request", 1)
                self.assertEqual(self.path.read_bytes(), before)

    def test_pending_reduction_blocks_amendment_and_stale_resolution(self):
        self.book()
        self.service.request_reduction("B1", [0], "Reduce one", 1)
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            self.service.amend_booking("B1", add_passengers=[dict(name="Extra", birth_date="1999-01-01")],
                                       expected_version=2)
        with self.assertRaises(BookingConflict):
            self.service.resolve_reduction("B1", True, "Stale approval", 1)
        self.assertEqual(self.path.read_bytes(), before)

    def test_reduction_approval_reprices_person_service_and_keeps_order_service(self):
        original = self.book()
        self.session.role = "User"
        self.service.request_reduction("B1", [0, 1], "Two passengers withdrew", 1)
        with self.assertRaises(PermissionError):
            self.service.resolve_reduction("B1", True, "Approve", 2)
        self.session.role = "Admin"
        self.service.resolve_reduction("B1", True, "Approved", 2)
        record = self.current()
        self.assertEqual(record["passengers"], original["passengers"][2:])
        services = {row["code"]: row for row in record["services"]}
        self.assertEqual((services["S1"]["quantity"], services["S1"]["total"]), (3, 30))
        self.assertEqual((services["S2"]["quantity"], services["S2"]["total"]), (1, 20))
        self.assertEqual(record["total"], 350)
        self.assertIsNone(record.get("reduction_request"))
        self.assertEqual(record["version"], 3)
        self.assertEqual(self.service.search()[0]["remaining"], 7)

    def test_reduction_rejection_preserves_people_price_and_seats(self):
        original = self.book()
        self.service.request_reduction("B1", [0], "Reduce one", 1)
        self.service.resolve_reduction("B1", False, "Rejected", 2)
        record = self.current()
        for field in ("passengers", "services", "total", "status"):
            self.assertEqual(record[field], original[field])
        self.assertIsNone(record.get("reduction_request"))
        self.assertEqual(record["version"], 3)

    def test_separate_contact_can_request_reduction_of_actual_passengers(self):
        self.assertNotIn(self.contact["name"], [person["name"] for person in self.people])
        self.book()
        self.session.role = "User"
        self.service.request_reduction("B1", [0], "Parent contacts for family", 1)
        self.assertIsNotNone(self.current().get("reduction_request"))

    def test_legacy_missing_passenger_ids_and_version_can_be_reduced(self):
        self.book()
        def make_legacy(state):
            record = state["bookings"]["B1"]
            record.pop("version")
            for person in record["passengers"]:
                person.pop("passenger_id", None)
        self.store.update(make_legacy)
        self.service.request_reduction("B1", [1], "Legacy request", expected_version=0)
        self.service.resolve_reduction("B1", True, "Approve legacy", expected_version=1)
        record = self.current()
        self.assertEqual(len(record["passengers"]), 4)
        self.assertEqual(record["total"], 460)
        self.assertEqual(record["version"], 2)


if __name__ == "__main__":
    unittest.main()
