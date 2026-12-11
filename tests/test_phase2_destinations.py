"""Shared catalog, legacy labels and frozen destination names."""
import unittest
from tests import test_phase2_departures as departures


class DestinationTests(unittest.TestCase):
    def setUp(self):
        departures.DepartureTests.setUp(self)
        self.service.save_destination("DD1", "Đại Nội", "Huế")

    def test_link_search_rename_and_snapshot(self):
        self.service.save_tour(**dict(self.tour, destination="Đại Nội", destination_id="DD1"))
        self.assertEqual(self.service.search(destination="đại nội")[0]["code"], "D1")
        self.service.book("B", "D1", self.contact, self.people)
        self.service.save_destination("DD1", "Hoàng thành", "Huế", existing=True)
        self.assertEqual(self.service.list_tours()[0]["destination"], "Hoàng thành")
        self.assertEqual(self.service.search()[0]["snapshot"]["destination"], "Đại Nội")
        with self.assertRaises(ValueError):
            self.service.delete_destination("DD1")

    def test_legacy_text_and_unused_delete(self):
        self.service.save_destination("DD2", "Huế", "Huế")
        self.assertNotIn("destination_id", self.service.list_tours()[0])
        with self.assertRaises(ValueError):
            self.service.delete_destination("DD2")
        self.service.delete_destination("DD1")
        self.assertEqual([p["code"] for p in self.service.list_destinations()], ["DD2"])

    def test_invalid_duplicate_and_stale_id(self):
        for code, name in [("dd1", "Khác"), ("DD2", " đại   NỘI "), ("", "Điểm"), ("DD2", " ")]:
            with self.subTest(code=code), self.assertRaises(ValueError):
                self.service.save_destination(code, name, "Huế")
        with self.assertRaises(ValueError):
            self.service.save_tour(**self.tour, destination_id="DD1")
        self.assertEqual(len(self.service.list_destinations()), 1)

    def test_roles(self):
        self.session.role = "User"
        self.assertEqual(self.service.list_destinations("huế")[0]["name"], "Đại Nội")
        with self.assertRaises(PermissionError):
            self.service.save_destination("DD2", "Khác", "Huế")
        with self.assertRaises(PermissionError):
            self.service.delete_destination("DD1")
