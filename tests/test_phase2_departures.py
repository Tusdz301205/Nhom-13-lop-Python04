"""Frozen fares, departure history and deletion safeguards."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from auth import Session
from service import TourService
from storage import JsonStore, StorageError
from tests import test_service as baseline


class DepartureTests(unittest.TestCase):
    def setUp(self):
        baseline.ServiceTests.setUp(self)
        self.session.username = "manager"
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        store = JsonStore(Path(folder.name) / "tours.json")
        store.update(lambda state: state.update(self.store.read()))
        self.store = store
        self.service = TourService(store, self.session, self.service.now)

    def test_family_registration_and_legacy_login_round_trip(self):
        service = self.service
        service.create_tour(**dict(self.tour, code="NEW"))
        service.create_departure("F", "NEW", "2027-01-03T08:00", 4)
        service.set_departure_open("F", True)
        family = self.people + [dict(name="Em bé", birth_date="2026-01-01")]
        preview = service.quote("F", family, ["S1"])
        self.assertNotIn(self.contact["name"], [p["name"] for p in family])
        service.book("ORDER", "F", self.contact, family, ["S1"], expected_quote=preview)
        reopened = JsonStore(self.store.path)
        saved = reopened.read()["bookings"]["ORDER"]
        self.assertEqual((saved["total"], len(saved["passengers"])), (230, 3))
        self.assertEqual(next(d for d in service.search() if d["code"] == "F")["remaining"], 1)

        def legacy(state):
            for dep in state["departures"].values():
                dep.pop("history", None)
            order = state["bookings"]["ORDER"]
            order.pop("version")
            for person in order["passengers"]:
                person.pop("passenger_id")

        reopened.update(legacy)
        before = reopened.path.read_bytes()
        session = Session(reopened.path.with_name("accounts.json"))
        session.setup_admin("Manager", "test-private123")
        session.login("Manager", "test-private123")
        app = TourService(JsonStore(reopened.path), session, service.now)
        self.assertEqual(len(app.list_tours()), 2)
        self.assertEqual(len(app.search()), 2)
        self.assertEqual(app.list_bookings()[0]["version"], 0)
        self.assertEqual(before, reopened.path.read_bytes())
        app.request_cancel("ORDER", "Lịch cá nhân", 0)
        app.resolve_cancel("ORDER", False, "Tiếp tục đi", 1)
        new = reopened.read()["bookings"]["ORDER"]
        self.assertEqual(new["contact"], self.contact)
        self.assertEqual(new["total"], saved["total"])
        self.assertEqual(new["status"], "confirmed")

    def test_birthday_preserves_fares_ids_and_frozen_services(self):
        child = dict(name="A", birth_date="2015-02-01")
        before = self.service.book("B", "D1", self.contact, [child], ["S1", "S2"])
        self.tour["price_bands"][1]["price"] = 500
        self.tour["services"][0]["price"] = 80
        self.service.save_tour(**self.tour)
        self.assertEqual(self.service.reschedule_departure("D1", "2027-02-01T09:00", "Dời lịch"), ["B"])
        self.assertEqual(self.service.list_bookings(), [before])
        new = self.service.amend_booking("B", add_passengers=[dict(child, name="B")], expected_version=1)
        self.assertEqual(new["passengers"][0], before["passengers"][0])
        self.assertEqual([(p["age"], p["price"]) for p in new["passengers"]], [(11, 50), (12, 100)])
        self.assertEqual(new["total"], 190)
        self.assertEqual(len({p["passenger_id"] for p in new["passengers"]}), 2)

    def test_empty_departure_history_and_sale(self):
        self.assertEqual(self.service.reschedule_departure("D1", "2027-01-02T10:00", "Đổi ngày"), [])
        with self.assertRaises(ValueError):
            self.service.update_capacity("D1", 1)
        self.service.update_departure_settings("D1", 1, 20, 3, "Đổi xe")
        self.service.set_tour_active("T1", False)
        self.service.cancel_departure("D1", "Bão")
        history = self.service.search()[0]["history"]
        self.assertEqual([i["action"] for i in history], ["created", "sales", "rescheduled", "settings", "sales", "cancelled"])
        event = history[3]
        self.assertEqual((event["actor"], event["reason"]), ("manager", "Đổi xe"))
        self.assertEqual(event["before"], dict(capacity=2, fixed_cost=40, per_person_cost=5))
        self.assertEqual(event["after"], dict(capacity=1, fixed_cost=20, per_person_cost=3))

    def test_same_price_new_schedule_requires_new_confirmation(self):
        preview = self.service.quote("D1", self.people)
        self.service.reschedule_departure("D1", "2027-01-01T09:00", "Đổi giờ")
        with self.assertRaises(ValueError):
            self.service.book("B", "D1", self.contact, self.people, expected_quote=preview)
        self.assertEqual(self.service.list_bookings(), [])

    def test_invalid_or_stale_date(self):
        before = self.store.read()
        for value in ["2026-12-01T00:00", "2027-02-30T12:00", "2027-02-02", "2027-02-01T08:00Z", None]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.service.reschedule_departure("D1", value, "Lý do")
        with self.assertRaises(ValueError):
            self.service.reschedule_departure("D1", "2027-01-02T09:00", " ")
        with self.assertRaises(ValueError):
            self.service.reschedule_departure("D1", "2027-01-02T09:00", "Đổi", expected_orders=["B"])
        self.assertEqual(self.store.read(), before)

    def test_delete_only_closed_unused(self):
        with self.assertRaises(ValueError):
            self.service.delete_departure("D1")
        self.service.set_departure_open("D1", False)
        self.service.delete_departure("D1")
        self.assertFalse(self.service.search())
        self.assertEqual(len(self.service.list_tours()), 1)

    def test_all_cancelled_still_protected(self):
        self.service.book("B", "D1", self.contact, self.people)
        self.service.direct_cancel("B", "Bận", 1)
        self.service.set_departure_open("D1", False)
        with self.assertRaises(ValueError):
            self.service.delete_departure("D1")
        self.assertTrue(self.service.search()[0]["locked"])

    def test_permissions_and_failed_write(self):
        before = self.store.path.read_bytes()
        self.session.role = "User"
        with self.assertRaises(PermissionError):
            self.service.delete_departure("D1")
        with self.assertRaises(PermissionError):
            self.service.reschedule_departure("D1", "2027-01-02T09:00", "Đổi")
        self.session.role = "Admin"
        with patch("storage.os.replace", side_effect=OSError("disk full")), self.assertRaises(StorageError):
            self.service.reschedule_departure("D1", "2027-01-02T09:00", "Đổi")
        self.assertEqual(self.store.path.read_bytes(), before)
