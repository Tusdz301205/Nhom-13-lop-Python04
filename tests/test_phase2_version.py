"""Shared booking access and optimistic concurrency through service entry points."""

from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from service import TourService
from services.base import BookingConflict
from storage import JsonStore
from tests import test_service as baseline


class BookingVersionTests(unittest.TestCase):
    setUp = baseline.ServiceTests.setUp
    book = baseline.ServiceTests.book

    def other_service(self, role="User", username="another-operator", store=None):
        session = baseline.Session()
        session.role = role
        session.username = username
        return TourService(store or self.store, session, self.service.now)

    def test_new_booking_starts_at_version_one(self):
        record = self.book()
        self.assertEqual(record["version"], 1)
        self.assertEqual(self.store.read()["bookings"]["B1"]["version"], 1)

    def test_shared_pool_allows_other_user_to_supplement_and_request_cancel(self):
        self.session.username = "first-operator"
        self.book(people=self.people[:1])
        other = self.other_service()
        listed = other.list_bookings()
        self.assertEqual([row["code"] for row in listed], ["B1"])
        self.assertEqual(listed[0]["created_by"], "first-operator")
        amended = other.amend_booking(
            "B1", add_passengers=self.people[1:], expected_version=1
        )
        self.assertEqual(amended["version"], 2)
        self.assertEqual(amended["history"][-1]["actor"], "another-operator")
        other.request_cancel("B1", "Customer request", expected_version=2)
        record = self.store.read()["bookings"]["B1"]
        self.assertEqual(record["version"], 3)
        self.assertIsNotNone(record["cancel_request"])
        with self.assertRaises(PermissionError):
            other.resolve_cancel("B1", True, "Approved", expected_version=3)

    def test_legacy_missing_version_is_zero_without_read_side_effects(self):
        self.book(people=self.people[:1])
        self.store.update(lambda state: state["bookings"]["B1"].pop("version"))
        before = self.store.read()
        listed = self.service.list_bookings()[0]
        self.assertEqual(listed.get("version", 0), 0)
        self.assertEqual(self.store.read(), before)
        amended = self.service.amend_booking(
            "B1", add_passengers=self.people[1:], expected_version=0
        )
        self.assertEqual(amended["version"], 1)

    def test_stale_amendment_preserves_passenger_indices_prices_and_history(self):
        self.book()
        stale = deepcopy(self.service.list_bookings()[0])
        self.other_service("Admin").amend_booking(
            "B1", remove_passenger_indices=[0], reason="First operator removes adult",
            expected_version=1,
        )
        before = self.store.read()
        with self.assertRaises(BookingConflict):
            self.service.amend_booking(
                "B1", remove_passenger_indices=[0], reason="Stale adult removal",
                expected_version=stale["version"],
            )
        self.assertEqual(self.store.read(), before)
        self.assertEqual(before["bookings"]["B1"]["passengers"][0]["name"], "B")

    def test_stale_cancel_request_is_rejected_atomically(self):
        self.book(people=self.people[:1])
        self.other_service().amend_booking(
            "B1", add_passengers=self.people[1:], expected_version=1
        )
        before = self.store.read()
        with self.assertRaises(BookingConflict):
            self.service.request_cancel("B1", "Outdated request", expected_version=1)
        self.assertEqual(self.store.read(), before)

    def test_stale_cancel_resolution_cannot_decide_replaced_request(self):
        self.book()
        self.service.request_cancel("B1", "Original request", expected_version=1)
        self.service.resolve_cancel("B1", False, "Keep original trip", expected_version=2)
        self.other_service().request_cancel("B1", "New request", expected_version=3)
        before = self.store.read()
        with self.assertRaises(BookingConflict):
            self.service.resolve_cancel("B1", True, "Stale approval", expected_version=2)
        self.assertEqual(self.store.read(), before)
        self.assertEqual(before["bookings"]["B1"]["version"], 4)
        self.assertEqual(before["bookings"]["B1"]["cancel_request"], "New request")

    def test_successful_resolution_increments_once_and_releases_seats(self):
        self.book()
        self.service.request_cancel("B1", "Cancel trip", expected_version=1)
        self.service.resolve_cancel("B1", True, "Approved", expected_version=2)
        record = self.store.read()["bookings"]["B1"]
        self.assertEqual(record["version"], 3)
        self.assertEqual(record["status"], "cancelled")
        self.assertIsNone(record["cancel_request"])
        self.assertEqual(self.service.search()[0]["remaining"], 2)

    def test_cascade_increments_only_bookings_that_change(self):
        self.service.update_capacity("D1", 3)
        self.book(people=self.people[:1])
        self.book("B2", people=self.people[:1])
        self.book("B3", people=self.people[:1])
        self.service.request_cancel("B1", "Already cancelled", expected_version=1)
        self.service.resolve_cancel("B1", True, "Approved", expected_version=2)
        self.service.request_cancel("B2", "Pending request", expected_version=1)
        before = self.store.read()
        self.service.cancel_departure("D1", "Weather")
        after = self.store.read()
        self.assertEqual(after["bookings"]["B1"], before["bookings"]["B1"])
        self.assertEqual(after["bookings"]["B2"]["version"], 3)
        self.assertEqual(after["bookings"]["B3"]["version"], 2)
        for code in ("B2", "B3"):
            self.assertEqual(after["bookings"][code]["status"], "cancelled")
            self.assertIsNone(after["bookings"][code]["cancel_request"])
            self.assertEqual(after["bookings"][code]["history"][-1]["action"],
                             "departure_cancelled")

    def test_expected_version_is_required_by_existing_mutation_callers(self):
        self.book(people=self.people[:1])
        before = self.store.read()
        with self.assertRaises(BookingConflict):
            self.service.amend_booking("B1", add_passengers=self.people[1:])
        self.assertEqual(self.store.read(), before)
        amended = self.service.amend_booking("B1", add_passengers=self.people[1:], expected_version=1)
        self.assertEqual(amended["version"], 2)
        with self.assertRaises(BookingConflict):
            self.service.request_cancel("B1", "Cancel trip")
        self.service.request_cancel("B1", "Cancel trip", expected_version=2)
        with self.assertRaises(BookingConflict):
            self.service.resolve_cancel("B1", False, "Keep trip")
        self.service.resolve_cancel("B1", False, "Keep trip", expected_version=3)
        self.assertEqual(self.store.read()["bookings"]["B1"]["version"], 4)

    def test_json_reopen_rejects_stale_write_and_preserves_file_and_backup(self):
        self.book(people=self.people[:1])
        with TemporaryDirectory(prefix="phase2-version-") as folder:
            path = Path(folder) / "tours.json"
            initial = self.store.read()
            initial["bookings"]["B1"].pop("version")
            store = JsonStore(path)
            store.update(lambda state: state.update(initial))
            first = self.other_service(store=store)
            second = self.other_service(store=JsonStore(path))
            self.assertEqual(first.list_bookings()[0].get("version", 0), 0)
            first.amend_booking("B1", add_passengers=self.people[1:], expected_version=0)
            before = path.read_bytes()
            backup = store.backup_path.read_bytes()
            with self.assertRaises(BookingConflict):
                second.request_cancel("B1", "Outdated request", expected_version=0)
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(store.backup_path.read_bytes(), backup)
            reopened = self.other_service("Admin", store=JsonStore(path))
            self.assertEqual(reopened.list_bookings()[0]["version"], 1)
            reopened.request_cancel("B1", "Current request", expected_version=1)
            self.assertEqual(JsonStore(path).read()["bookings"]["B1"]["version"], 2)


if __name__ == "__main__":
    unittest.main()
