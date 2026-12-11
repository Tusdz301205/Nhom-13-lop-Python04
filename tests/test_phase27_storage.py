"""Regression checks for legacy JSON, locked prices and failed writes."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from storage import JsonStore, StorageError
from tests import test_service as baseline


class Phase27StorageTests(unittest.TestCase):
    def setUp(self):
        baseline.ServiceTests.setUp(self)
        folder = TemporaryDirectory(prefix="phase27-storage-")
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "tours.json"
        state = self.store.read()
        self.store = JsonStore(self.path)
        self.store.update(lambda current: current.update(state))
        self.service.store = self.store

    def write_raw(self, state):
        self.path.write_text(json.dumps(state, ensure_ascii=False), encoding="utf8")

    def book(self):
        return self.service.book("B1", "D1", self.contact, self.people, ["S1", "S2"])

    def assert_invalid_order(self, change, message):
        self.book()
        state = self.store.read()
        change(state["bookings"]["B1"])
        self.write_raw(state)
        before = self.path.read_bytes()
        backup = self.store.backup_path.read_bytes()
        with self.assertRaisesRegex(StorageError, message):
            self.service.statistics()
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(self.store.backup_path.read_bytes(), backup)

    def test_legacy_unlocked_missing_snapshot_reads_without_writing(self):
        fixture = Path(__file__).with_name("fixtures") / "phase27_legacy_unlocked.json"
        self.path.write_bytes(fixture.read_bytes())
        before = self.path.read_bytes()
        self.assertIsNone(self.store.read()["departures"]["D1"]["snapshot"])
        self.assertEqual(len(self.service.search()), 1)
        self.assertEqual(len(self.service.statistics()), 1)
        self.assertEqual(self.path.read_bytes(), before)

    def test_locked_missing_snapshot_has_context(self):
        fixture = Path(__file__).with_name("fixtures") / "phase27_locked_missing_snapshot.json"
        self.path.write_bytes(fixture.read_bytes())
        with self.assertRaisesRegex(StorageError, "D1.*snapshot"):
            self.store.read()

    def test_legacy_order_optional_fields_remain_optional(self):
        original = self.book()
        state = self.store.read()
        for field in ("version", "created_at", "created_by"):
            state["bookings"]["B1"].pop(field, None)
        for person in state["bookings"]["B1"]["passengers"]:
            person.pop("passenger_id", None)
        self.write_raw(state)
        self.assertEqual(self.service.list_bookings()[0]["version"], 0)
        self.assertEqual(self.service.statistics()[0]["revenue"], original["total"])

    def test_confirmed_passengers_cannot_exceed_capacity_on_read(self):
        self.book()
        state = self.store.read()
        state["departures"]["D1"]["capacity"] = 1
        self.write_raw(state)
        before = self.path.read_bytes()
        with self.assertRaisesRegex(StorageError, "D1.*vượt sức chứa"):
            self.store.read()
        self.assertEqual(self.path.read_bytes(), before)

    def test_restore_refuses_over_capacity_backup_without_writing(self):
        self.book()
        state = self.store.read()
        state["departures"]["D1"]["capacity"] = 1
        self.store.backup_path.write_text(json.dumps(state, ensure_ascii=False), encoding="utf8")
        live = self.path.read_bytes()
        backup = self.store.backup_path.read_bytes()
        with self.assertRaisesRegex(StorageError, "D1.*vượt sức chứa"):
            self.store.restore_backup()
        self.assertEqual(self.path.read_bytes(), live)
        self.assertEqual(self.store.backup_path.read_bytes(), backup)
        self.assertEqual(list(self.path.parent.glob("*.before-restore-*")), [])

    def test_cancelled_passengers_do_not_use_capacity_on_read(self):
        self.book()
        self.service.direct_cancel("B1", "Hủy thử", 1)
        self.service.update_capacity("D1", 1, reason="Giảm xe sau khi hủy")
        self.assertEqual(self.store.read()["departures"]["D1"]["capacity"], 1)


    def test_wrong_total_never_reaches_statistics(self):
        self.assert_invalid_order(lambda order: order.update(total=999), "B1.*tổng tiền")

    def test_negative_ticket_rejected(self):
        self.assert_invalid_order(lambda order: order["passengers"][0].update(price=-1), "B1.*hành khách")

    def test_wrong_positive_ticket_rejected_even_when_total_matches(self):
        def damage(order):
            order["passengers"][0]["price"] += 5
            order["total"] += 5
        self.assert_invalid_order(damage, "snapshot")

    def test_person_service_quantity_matches_passenger_count(self):
        self.assert_invalid_order(lambda order: order["services"][0].update(quantity=1), "S1.*số lượng")

    def test_order_service_quantity_is_one(self):
        self.assert_invalid_order(lambda order: order["services"][1].update(quantity=2), "S2.*số lượng")

    def test_wrong_line_total_rejected(self):
        self.assert_invalid_order(lambda order: order["services"][0].update(total=999), "S1.*thành tiền")

    def test_non_integer_money_is_rejected(self):
        self.book()
        original = self.path.read_bytes()
        for invalid in (True, 100.5, "100", None):
            with self.subTest(value=invalid):
                state = json.loads(original)
                state["bookings"]["B1"]["passengers"][0]["price"] = invalid
                self.write_raw(state)
                with self.assertRaisesRegex(StorageError, "B1.*price"):
                    self.store.read()

    def test_zero_ticket_and_free_service_are_valid(self):
        state = self.store.read()
        for band in state["tours"]["T1"]["price_bands"]:
            band["price"] = 0
        for item in state["tours"]["T1"]["services"]:
            item["price"] = 0
        self.write_raw(state)
        self.assertEqual(self.book()["total"], 0)
        self.assertEqual(self.service.statistics()[0]["revenue"], 0)

    def test_service_unit_and_price_match_snapshot(self):
        self.book()
        original = self.path.read_bytes()
        for change in (dict(price=-1), dict(price=11), dict(unit="invalid")):
            with self.subTest(change=change):
                state = json.loads(original)
                state["bookings"]["B1"]["services"][0].update(change)
                self.write_raw(state)
                with self.assertRaisesRegex(StorageError, "S1"):
                    self.service.statistics()

    def test_cancelled_order_keeps_historical_total(self):
        original = self.book()
        state = self.store.read()
        state["bookings"]["B1"]["status"] = "cancelled"
        self.write_raw(state)
        self.assertEqual(self.store.read()["bookings"]["B1"]["total"], original["total"])
        self.assertEqual(self.service.statistics()[0]["revenue"], 0)

    def test_reschedule_keeps_stored_age_and_fare(self):
        original = self.book()
        state = self.store.read()
        state["departures"]["D1"]["starts_at"] = "2037-01-01T08:00"
        self.write_raw(state)
        self.assertEqual(self.store.read()["bookings"]["B1"], original)

    def test_main_replace_failure_preserves_readable_previous_state(self):
        original = self.store.read()
        original_bytes = self.path.read_bytes()
        real_replace = self.store._replace
        def fail_main(path, state):
            if path == self.path:
                raise OSError("Simulated disk failure at main replacement")
            real_replace(path, state)
        with patch.object(self.store, "_replace", side_effect=fail_main):
            with self.assertRaises(StorageError):
                self.store.update(lambda state: state["departures"]["D1"].update(capacity=3))
        self.assertEqual(self.path.read_bytes(), original_bytes)
        self.assertEqual(self.store.read(), original)
        self.assertEqual(json.loads(self.store.backup_path.read_text("utf8")), original)
        self.assertEqual(list(self.path.parent.glob("tours.json.*")), [self.store.backup_path])

    def test_backup_failure_preserves_main_and_existing_backup(self):
        original = self.path.read_bytes()
        self.store.backup_path.write_bytes(b"older backup deliberately different")
        backup = self.store.backup_path.read_bytes()
        with patch("storage.os.replace", side_effect=OSError("Simulated backup write failure")):
            with self.assertRaises(StorageError):
                self.store.update(lambda state: state["departures"]["D1"].update(capacity=3))
        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(self.store.backup_path.read_bytes(), backup)
        self.assertEqual(self.store.read()["departures"]["D1"]["capacity"], 2)

    def test_different_backup_is_not_used_silently(self):
        self.store.update(lambda state: state["departures"]["D1"].update(capacity=3))
        self.assertEqual(self.store.read()["departures"]["D1"]["capacity"], 3)
        self.assertEqual(json.loads(self.store.backup_path.read_text("utf8"))["departures"]["D1"]["capacity"], 2)
        self.path.write_text("broken", encoding="utf8")
        with self.assertRaises(StorageError):
            self.store.read()


if __name__ == "__main__":
    unittest.main()
