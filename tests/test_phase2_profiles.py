"""Customer profiles remain separate from immutable booking snapshots."""

from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from service import TourService
from storage import JsonStore, StorageError
from tests import test_service as baseline


class CustomerProfileTests(unittest.TestCase):
    def setUp(self):
        baseline.ServiceTests.setUp(self)
        folder = TemporaryDirectory(prefix="phase2-customers-")
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "tours.json"
        initial = self.store.read()
        self.store = JsonStore(self.path)
        self.store.update(lambda state: state.update(initial))
        self.service = TourService(self.store, self.session, self.service.now)
        self.service.update_capacity("D1", 10)

    def book(self, code="B1", contact=None, passengers=None, **options):
        return self.service.book(
            code, "D1", contact or self.contact,
            passengers or self.people[:1], **options,
        )

    def test_booking_without_save_profile_does_not_create_customer(self):
        record = self.book()
        self.assertEqual(self.service.list_customers(), [])
        self.assertIsNone(record.get("customer_id"))
        self.assertEqual(record["contact"], self.contact)

    def test_save_profile_creates_customer_and_reopens_with_passenger_ids(self):
        record = self.book(save_profile=True)
        customers = self.service.list_customers()
        self.assertEqual(len(customers), 1)
        profile = customers[0]
        self.assertEqual(record["customer_id"], profile["id"])
        for field in ("name", "email", "phone"):
            self.assertEqual(profile[field], self.contact[field])
        self.assertEqual(len(profile["passengers"]), 1)
        passenger = profile["passengers"][0]
        self.assertTrue(passenger["id"])
        self.assertEqual(passenger["name"], self.people[0]["name"])
        self.assertEqual(passenger["birth_date"], self.people[0]["birth_date"])
        reopened = TourService(JsonStore(self.path), self.session, self.service.now)
        self.assertEqual(reopened.list_customers(), customers)
        self.assertEqual(reopened.list_bookings()[0], record)

    def test_customer_search_matches_name_and_phone(self):
        self.book(save_profile=True)
        profile = self.service.list_customers()[0]
        for query in (self.contact["name"].upper(), "  " + self.contact["name"] + "  ", "091234"):
            with self.subTest(query=query):
                self.assertEqual(self.service.list_customers(query), [profile])
        self.assertEqual(self.service.list_customers("no-matching-profile"), [])

    def test_explicit_save_updates_selected_profile_and_preserves_old_booking(self):
        original = self.book(save_profile=True)
        profile = self.service.list_customers()[0]
        profile_passenger = profile["passengers"][0]
        changed_contact = dict(name="Updated contact", email="updated@example.com", phone="0987654321")
        passenger = dict(name="Updated passenger", birth_date="2001-02-03",
                         profile_id=profile_passenger["id"], representative=True)
        changed = self.book("B2", contact=changed_contact, passengers=[passenger],
                            customer_id=profile["id"], save_profile=True)
        updated = self.service.list_customers()[0]
        self.assertEqual(len(self.service.list_customers()), 1)
        self.assertEqual(updated["id"], profile["id"])
        self.assertEqual(updated["name"], "Updated contact")
        self.assertEqual(updated["email"], "updated@example.com")
        self.assertEqual(updated["phone"], "0987654321")
        self.assertEqual(updated["passengers"][0]["id"], profile_passenger["id"])
        self.assertEqual(updated["passengers"][0]["name"], "Updated passenger")
        self.assertEqual(changed["passengers"][0]["profile_id"], profile_passenger["id"])
        self.assertTrue(changed["passengers"][0]["representative"])
        self.assertEqual(self.store.read()["bookings"]["B1"], original)

    def test_selected_profile_is_not_updated_without_explicit_save(self):
        self.book(save_profile=True)
        profile = self.service.list_customers()[0]
        changed_contact = dict(name="Booking only", email="booking@example.com", phone="0987654321")
        passenger = dict(name="Snapshot only", birth_date="2002-03-04",
                         profile_id=profile["passengers"][0]["id"])
        record = self.book("B2", contact=changed_contact, passengers=[passenger],
                           customer_id=profile["id"])
        self.assertEqual(self.service.list_customers(), [profile])
        self.assertEqual(record["contact"], changed_contact)
        self.assertEqual(record["passengers"][0]["name"], "Snapshot only")

    def test_equal_contact_does_not_implicitly_merge_separate_customers(self):
        first = self.book(save_profile=True)
        second = self.book("B2", save_profile=True)
        self.assertNotEqual(first["customer_id"], second["customer_id"])
        self.assertEqual(len(self.service.list_customers()), 2)

    def test_unknown_customer_rejects_entire_booking(self):
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            self.book(customer_id="missing-customer", save_profile=True)
        self.assertEqual(self.path.read_bytes(), before)

    def test_passenger_profile_must_belong_to_selected_customer(self):
        self.book(save_profile=True)
        first = self.service.list_customers()[0]
        self.book("B2", save_profile=True)
        second = next(profile for profile in self.service.list_customers()
                      if profile["id"] != first["id"])
        passenger = deepcopy(self.people[0])
        passenger["profile_id"] = first["passengers"][0]["id"]
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            self.book("B3", passengers=[passenger], customer_id=second["id"], save_profile=True)
        self.assertEqual(self.path.read_bytes(), before)

    def test_failed_capacity_check_does_not_save_customer_or_lock_departure(self):
        self.service.update_capacity("D1", 1, reason="Giới hạn chỗ kiểm thử")
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            self.book(passengers=self.people, save_profile=True)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(self.service.list_customers(), [])
        self.assertFalse(self.store.read()["departures"]["D1"]["locked"])

    def test_failed_json_replace_saves_neither_booking_nor_customer(self):
        before = self.path.read_bytes()
        with patch("storage.os.replace", side_effect=OSError("Simulated storage failure")):
            with self.assertRaises(StorageError):
                self.book(save_profile=True)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(self.service.list_customers(), [])
        self.assertEqual(self.store.read()["bookings"], {})

    def test_customer_directory_requires_authenticated_role(self):
        self.session.role = None
        with self.assertRaises(PermissionError):
            self.service.list_customers()

    def test_quote_does_not_create_customer_or_booking(self):
        passenger = dict(self.people[0], representative=True)
        before = self.path.read_bytes()
        quote = self.service.quote("D1", [passenger])
        self.assertTrue(quote["passengers"][0]["representative"])
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(self.service.list_customers(), [])

    def test_duplicate_saved_passenger_is_rejected_atomically(self):
        self.book(save_profile=True)
        profile = self.service.list_customers()[0]
        identifier = profile["passengers"][0]["id"]
        first = dict(self.people[0], profile_id=identifier)
        second = dict(self.people[1], profile_id=identifier)
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            self.book("B2", passengers=[first, second], customer_id=profile["id"], save_profile=True)
        self.assertEqual(self.path.read_bytes(), before)

    def test_representative_age_at_departure(self):
        before = self.path.read_bytes()
        for birth in ("2026-11-01", "2009-01-02"):
            passenger = dict(name="Khách", birth_date=birth, age=18, representative=True)
            with self.assertRaisesRegex(ValueError, "đủ 18 tuổi"):
                self.service.quote("D1", [passenger])
            with self.assertRaisesRegex(ValueError, "đủ 18 tuổi"):
                self.book(passengers=[passenger], save_profile=True)
            self.assertEqual(self.path.read_bytes(), before)
        adult = dict(name="Khách", birth_date="2009-01-01", representative=True)
        self.assertTrue(self.book(passengers=[adult])["passengers"][0]["representative"])

    def test_multiple_representatives_are_rejected_atomically(self):
        passengers = [dict(person, representative=True, birth_date="1990-01-01") for person in self.people]
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            self.book(passengers=passengers, save_profile=True)
        self.assertEqual(self.path.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
