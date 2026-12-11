"""F-01/F-03 protect viewed passenger selections and confirmed identities."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from service import TourService
from services.base import BookingConflict
from storage import JsonStore
from tests import test_service as baseline


class BookingSafetyTests(unittest.TestCase):
    def setUp(self):
        baseline.ServiceTests.setUp(self)
        folder = TemporaryDirectory(prefix="phase27-booking-")
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "tours.json"
        initial = self.store.read()
        self.store = JsonStore(self.path)
        self.store.update(lambda state: state.update(initial))
        self.service = TourService(self.store, self.session, self.service.now)
        self.service.update_capacity("D1", 10)
        self.people = [dict(name=name, birth_date="1990-01-01") for name in "ABC"]
        self.service.book("B1", "D1", self.contact, self.people, ["S1", "S2"])

    def assert_unchanged(self, operation, error=ValueError):
        before = self.path.read_bytes()
        backup = self.store.backup_path.read_bytes()
        with self.assertRaises(error):
            operation()
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(self.store.backup_path.read_bytes(), backup)

    def test_stale_abc_selection_cannot_remove_c_in_place_of_b(self):
        old = self.service.list_bookings()[0]
        self.service.amend_booking("B1", remove_passenger_indices=[0], reason="A withdrew",
                                   expected_version=old["version"])
        for version in (old["version"], None):
            with self.subTest(version=version):
                self.assert_unchanged(lambda: self.service.amend_booking(
                    "B1", remove_passenger_indices=[1], reason="B withdrew",
                    expected_version=version), BookingConflict)
                self.assert_unchanged(lambda: self.service.request_reduction(
                    "B1", [1], "B withdrew", version), BookingConflict)
        self.assertEqual([p["name"] for p in self.service.list_bookings()[0]["passengers"]], ["B", "C"])

    def test_public_mutations_reject_none_and_invalid_versions_without_writes(self):
        for version in (None, True, "1", -1):
            operations = [
                lambda: self.service.amend_booking("B1", remove_passenger_indices=[0],
                                                   reason="Reason", expected_version=version),
                lambda: self.service.request_cancel("B1", "Reason", version),
                lambda: self.service.resolve_cancel("B1", True, "Reason", version),
                lambda: self.service.direct_cancel("B1", "Reason", version),
                lambda: self.service.request_reduction("B1", [0], "Reason", version),
                lambda: self.service.resolve_reduction("B1", True, "Reason", version),
            ]
            for operation in operations:
                with self.subTest(version=version, operation=operation):
                    self.assert_unchanged(operation, BookingConflict)

    def test_add_and_remove_passengers_are_separate_operations(self):
        new = [dict(name="New person", birth_date="1995-01-01")]
        for removals in ([0], [0, 1, 2]):
            with self.subTest(removals=removals):
                self.assert_unchanged(lambda: self.service.amend_booking(
                    "B1", add_passengers=new, remove_passenger_indices=removals,
                    reason="Replace", expected_version=1))

    def test_full_reduction_requires_cancellation(self):
        self.assert_unchanged(lambda: self.service.amend_booking(
            "B1", remove_passenger_indices=[0, 1, 2], reason="Everyone withdrew", expected_version=1))

    def test_separate_addition_then_partial_reduction_preserve_price_and_identity(self):
        added = self.service.amend_booking("B1", add_passengers=[dict(name="D", birth_date="1995-01-01")],
                                          expected_version=1)
        self.assertEqual((len(added["passengers"]), added["total"]), (4, 460))
        reduced = self.service.amend_booking("B1", remove_passenger_indices=[1],
                                            reason="B withdrew", expected_version=2)
        self.assertEqual([p["name"] for p in reduced["passengers"]], ["A", "C", "D"])
        self.assertEqual(reduced["total"], 350)
        self.assertEqual(reduced["passengers"][1]["passenger_id"], added["passengers"][2]["passenger_id"])
        self.assertEqual(len(reduced["history"]), 2)


if __name__ == "__main__":
    unittest.main()
