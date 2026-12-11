from datetime import date
import unittest
from models.pricing import AgeBandFarePolicy, ConfirmedFarePolicy, priced_tickets
from tests import test_service as baseline


class FareTests(unittest.TestCase):
    setUp = baseline.ServiceTests.setUp

    def test_shared_dispatch_at_birthday_and_free_band(self):
        bands = [dict(min_age=0, max_age=1, price=0), dict(min_age=2, max_age=120, price=75)]
        people = [dict(birth_date="2025-01-02", age=0, price=10), dict(birth_date="2025-01-01", age=0, price=10)]
        current = AgeBandFarePolicy(bands, date(2027, 1, 1), date(2026, 12, 1))
        for policy, expected in ((current, [0, 75]), (ConfirmedFarePolicy(), [10, 10])):
            self.assertEqual([p["price"] for p in priced_tickets(people, policy)], expected)

    def test_new_passenger_cannot_supply_a_confirmed_price(self):
        person = dict(self.people[0], price=0, age=1, passenger_id="invented")
        booked = self.service.book("B", "D1", self.contact, [person])
        self.assertEqual(booked["total"], 100)
        self.assertNotEqual(booked["passengers"][0]["passenger_id"], "invented")
