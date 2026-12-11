from random import Random
import unittest
from tests import test_service as baseline


class DiscoveryTests(unittest.TestCase):
    setUp = baseline.ServiceTests.setUp

    def test_empty_full_inactive_and_reference_only(self):
        self.assertIsNone(self.service.random_suggestion("destination"))
        self.service.save_destination("DD", "Huế", "Huế")
        self.service.book("B", "D1", self.contact, self.people)
        self.assertIsNone(self.service.random_suggestion("departure"))
        self.assertEqual(self.service.random_suggestion("destination")["code"], "DD")
        self.service.set_tour_active("T1", False)
        self.assertEqual(self.service.available_departures(), [])

    def test_reproducible_choice_without_writes(self):
        self.assertEqual(self.service.random_suggestion("departure")["code"], "D1")
        self.service.create_departure("D2", "T1", "2027-01-03T08:00", 8)
        self.service.set_departure_open("D2", True)
        before = self.store.read()
        for seed in range(6):
            choice = self.service.random_suggestion("departure", Random(seed))
            self.assertIn(choice["code"], {"D1", "D2"})
            self.assertEqual(choice, self.service.random_suggestion("departure", Random(seed)))
        self.assertEqual(before, self.store.read())

    def test_ranking_soft_budget_hard_date_and_seats(self):
        before = self.store.read()
        row, = self.service.recommend(2, budget=100, day="2027-01-01", destination="huế", days=1)
        self.assertEqual((row["estimate"], row["score"]), (200, 83.3))
        self.assertIn("vượt ngân sách", row["reason"])
        self.assertEqual(self.service.recommend(3), [])
        self.assertEqual(self.service.recommend(1, day="2027-01-03"), [])
        self.assertEqual(before, self.store.read())

    def test_stable_ties_one_best_departure_per_tour(self):
        self.service.create_tour(**dict(self.tour, code="T2", destination="Hà Nội"))
        for code, tour in (("D2", "T2"), ("D3", "T1")):
            self.service.create_departure(code, tour, "2027-01-01T08:00", 4)
            self.service.set_departure_open(code, True)
        self.assertEqual([r["code"] for r in self.service.recommend(1)], ["D1", "D2"])
        self.assertEqual(self.service.recommend(1, destination="Hà Nội")[0]["tour_code"], "T2")
        self.service.set_tour_active("T2", False)
        self.assertEqual(len(self.service.recommend(1)), 1)
