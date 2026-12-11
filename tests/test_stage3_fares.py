from datetime import date
import unittest
from models.pricing import AgeBandFarePolicy, ConfirmedFarePolicy, age_band_label, fare_for_age, priced_tickets
from program_export import render_program
from storage import JsonStore
from tests import test_phase2_departures as disk_baseline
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


class OpenAdultBandTests(unittest.TestCase):
    setUp = disk_baseline.DepartureTests.setUp

    @staticmethod
    def bands(start=12):
        return [dict(min_age=0, max_age=4, price=0, is_adult=False),
                dict(min_age=5, max_age=start - 1, price=50, is_adult=False),
                dict(min_age=start, max_age=130, price=100, is_adult=True)]

    def test_boundaries_respect_each_tours_existing_threshold(self):
        for start in (10, 12, 13):
            bands = self.bands(start)
            with self.subTest(start=start):
                self.assertEqual([fare_for_age(bands, a) for a in (-1, 0, 4, 5, start-1, start, 130, 131)],
                                 [None, 0, 0, 50, 50, 100, 100, 100])
                self.assertEqual(age_band_label(bands, bands[-1]), f"Từ {start} tuổi trở lên")
        self.assertIsNone(fare_for_age([], 131))

    def test_honours_finite_and_custom_bands_with_or_without_flags(self):
        bands = self.bands()
        bands[-1]["max_age"] = 120
        self.assertIsNone(fare_for_age(bands, 121))
        self.assertEqual(age_band_label(bands, bands[-1]), "12–120 tuổi")
        bands[-1]["max_age"] = 130
        bands.append(dict(min_age=131, max_age=145, price=80, is_adult=False))
        self.assertEqual((fare_for_age(bands, 131), fare_for_age(bands, 146)), (80, None))
        self.assertEqual(age_band_label(bands, bands[-2]), "12–130 tuổi")
        legacy = [{k: v for k, v in b.items() if k != "is_adult"} for b in self.bands()]
        self.assertEqual(fare_for_age(legacy, 131), 100)
        legacy[-1]["is_adult"] = False
        self.assertIsNone(fare_for_age(legacy, 131))

    def test_quote_book_reopen_snapshot_and_capacity_for_131_and_free_child(self):
        self.tour["price_bands"] = self.bands()
        self.service.save_tour(**self.tour)
        people = [dict(name="A", birth_date="1896-01-01"), dict(name="B", birth_date="2024-01-01")]
        before = self.store.path.read_bytes()
        quote = self.service.quote("D1", people, ["S1", "S2"])
        self.assertEqual(self.store.path.read_bytes(), before)
        self.assertEqual([(p["age"], p["price"]) for p in quote["passengers"]], [(131, 100), (3, 0)])
        self.assertEqual(quote["total"], 140)  # 100 + 0 + 2 × 10 + 20
        self.service.book("B", "D1", self.contact, people, ["S1", "S2"], expected_quote=quote)
        self.assertEqual(self.service.search()[0]["remaining"], 0)
        self.tour = self.service.list_tours()[0]
        self.tour["price_bands"][-1]["price"] = 999
        self.service.save_tour(**self.tour)
        saved = JsonStore(self.store.path).read()
        self.assertEqual(saved["bookings"]["B"]["total"], 140)
        self.assertEqual(saved["departures"]["D1"]["snapshot"]["price_bands"], self.bands())
        self.assertEqual(saved["tours"]["T1"]["price_bands"][-1]["max_age"], 130)

    def test_html_export_uses_same_label_and_free_price(self):
        self.tour["price_bands"] = self.bands()
        self.service.save_tour(**self.tour)
        html = render_program(self.service.tour_program(tour_code="T1"))
        self.assertIn("Từ 12 tuổi trở lên", html)
        self.assertIn("<td>Miễn phí</td>", html)
        self.assertNotIn("12–130", html)
