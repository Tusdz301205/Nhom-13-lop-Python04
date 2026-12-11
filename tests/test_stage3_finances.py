import unittest
from tests import test_service as baseline


class FinanceTests(unittest.TestCase):
    setUp = baseline.ServiceTests.setUp

    def test_empty_loss_exact_capacity_and_small_contribution(self):
        before = self.store.read()
        self.assertEqual(self.service.finances("D1", 25)["additional"], 2)
        row = self.service.finances("D1", 24)
        self.assertIsNone(row["additional"])
        self.assertIn("sức chứa", row["outcome"])
        for price in (0, 4, 5):
            row = self.service.finances("D1", price)
            self.assertIsNone(row["margin"])
            self.assertIsNone(row["break_even_count"])
            self.assertEqual(row["profit"], -40)
        self.assertEqual(before, self.store.read())

    def test_actual_revenue_uses_child_price_and_both_services(self):
        self.tour["price_bands"][0]["price"] = 0
        self.service.save_tour(**self.tour)
        order = self.service.book("B", "D1", self.contact, self.people, ["S1", "S2"])
        row = self.service.finances("D1")
        self.assertEqual(row["revenue"], order["total"])
        self.assertEqual((row["revenue"], row["fixed_cost"], row["variable_cost"], row["profit"]), (140, 40, 10, 90))
        self.assertAlmostEqual(row["margin"], 90 / 140)
        self.assertEqual((row["additional"], row["assumed_fare"]), (0, 100))
        self.service.request_cancel("B", "Bận", 1)
        self.assertEqual(self.service.finances("D1"), row)
        self.service.resolve_cancel("B", True, "Duyệt", 2)
        self.assertEqual(self.service.finances("D1")["revenue"], 0)

    def test_free_no_fixed_cost_and_role(self):
        self.service.update_departure_settings("D1", 2, 0, 0)
        self.assertEqual(self.service.finances("D1", 0)["break_even_count"], 0)
        self.session.role = "User"
        with self.assertRaises(PermissionError):
            self.service.finances("D1")
