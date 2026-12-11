from copy import deepcopy
import unittest
from tests import test_service as baseline
from repositories import DomainMapper


class UpgradeTests(unittest.TestCase):
    setUp = baseline.ServiceTests.setUp
    book = baseline.ServiceTests.book

    def test_adult_fare_can_be_lower_than_child(self):
        self.tour["price_bands"][0]["price"] = 300
        self.tour["price_bands"][1]["price"] = 100
        self.tour["price_bands"][1]["is_adult"] = True
        self.service.save_tour(**self.tour)
        self.assertEqual(self.service.search()[0]["price"], 100)
        self.assertEqual(len(self.service.search(min_price=99, max_price=101)), 1)

    def test_legacy_uses_age18_not_max(self):
        self.tour["price_bands"][0]["price"] = 300
        self.service.save_tour(**self.tour)
        self.assertEqual(self.service.search()[0]["price"], 100)

    def test_explicit_adult_flag_must_be_unique(self):
        for band in self.tour["price_bands"]:
            band["is_adult"] = True
        with self.assertRaises(ValueError):
            self.service.save_tour(**self.tour)

    def test_departure_service_subset_and_preview(self):
        self.service.create_departure("D2", "T1", "2027-01-02T08:00", 2, service_codes=["S1"])
        self.service.set_departure_open("D2", True)
        quote = self.service.quote("D2", self.people, ["S1"])
        booking = self.service.book("B2", "D2", self.contact, self.people, ["S1"])
        self.assertEqual(quote["total"], booking["total"])
        self.assertEqual(quote["total"], 170)
        self.assertEqual(
            [s["code"] for s in self.service.search(day="2027-01-02")[0]["services"]], ["S1"]
        )
        with self.assertRaises(ValueError):
            self.service.quote("D2", self.people, ["S2"])

    def test_preview_does_not_write(self):
        before = self.store.read()
        self.service.quote("D1", self.people, ["S1"])
        self.assertEqual(self.store.read(), before)

    def test_free_ticket_is_exact_domain_total(self):
        for b in self.tour["price_bands"]:
            b["price"] = 0
        self.service.save_tour(**self.tour)
        quote = self.service.quote("D1", self.people)
        self.assertEqual(quote["total"], 0)
        record = self.service.book("B0", "D1", self.contact, self.people)
        self.assertEqual(DomainMapper.booking(record).tong_tien, 0)

    def test_quote_preserves_locked_prices(self):
        self.book(people=self.people[:1])
        self.tour["price_bands"][1]["price"] = 900
        self.service.save_tour(**self.tour)
        self.assertEqual(self.service.quote("D1", self.people[:1])["total"], 100)

    def test_duplicate_departure_services(self):
        with self.assertRaises(ValueError):
            self.service.create_departure("D2", "T1", "2027-01-02T08:00", 2, service_codes=["S1", "S1"])

    def test_draft_without_adult_price_remains_visible(self):
        self.tour["active"] = False
        self.tour["price_bands"] = []
        self.service.save_tour(**self.tour)
        self.assertIsNone(self.service.search()[0]["price"])
        self.assertEqual(self.service.search(max_price=1000), [])
        with self.assertRaises(ValueError):
            self.service.set_tour_active("T1", True)

    def test_legacy_date_remains_unknown(self):
        record = self.book()
        record.pop("created_at")
        self.assertIsNone(DomainMapper.booking(record).ngay_dat)

    def test_stale_preview_rejected_atomically(self):
        preview = self.service.quote("D1", self.people, ["S1"])
        self.tour["price_bands"][1]["price"] += 1
        self.service.save_tour(**self.tour)
        before = self.store.read()
        with self.assertRaisesRegex(ValueError, "xem trước"):
            self.service.book("B2", "D1", self.contact, self.people, ["S1"], expected_quote=preview)
        self.assertEqual(self.store.read(), before)

    def test_same_fare_and_time_stale_itinerary_is_rejected_atomically(self):
        preview = self.service.quote("D1", self.people)
        self.tour["name"] = "Chương trình mới"
        self.tour["itinerary"][0]["activities"][0]["description"] = "Hoạt động đã cập nhật"
        self.service.save_tour(**self.tour)
        fresh = self.service.quote("D1", self.people)
        self.assertEqual((fresh["total"], fresh["starts_at"]), (preview["total"], preview["starts_at"]))
        before = self.store.read()
        with self.assertRaisesRegex(ValueError, "xem trước"):
            self.service.book("B2", "D1", self.contact, self.people, expected_quote=preview)
        self.assertEqual(self.store.read(), before)
        self.service.book("B2", "D1", self.contact, self.people, expected_quote=fresh)
        self.assertEqual(self.store.read()["departures"]["D1"]["snapshot"]["name"], "Chương trình mới")

    def test_locked_program_stays_snapshot_and_quote_cannot_cross_departures(self):
        self.book(people=self.people[:1])
        preview = self.service.quote("D1", self.people[:1])
        self.tour["name"] = "Chương trình thay đổi"
        self.service.save_tour(**self.tour)
        self.assertEqual(preview, self.service.quote("D1", self.people[:1]))
        self.service.create_departure("D2", "T1", preview["starts_at"], 2)
        self.service.set_departure_open("D2", True)
        with self.assertRaisesRegex(ValueError, "xem trước"):
            self.service.book("OTHER", "D2", self.contact, self.people[:1], expected_quote=preview)


    def test_same_total_different_breakdown_rejected(self):
        preview = self.service.quote("D1", self.people)
        self.tour["price_bands"][0]["price"] += 10
        self.tour["price_bands"][1]["price"] -= 10
        self.service.save_tour(**self.tour)
        with self.assertRaises(ValueError):
            self.service.book("B2", "D1", self.contact, self.people, expected_quote=preview)

    def test_current_preview_and_real_actor(self):
        self.session.username = "test-admin"
        preview = self.service.quote("D1", self.people, ["S1"])
        row = self.service.book("B2", "D1", self.contact, self.people, ["S1"], expected_quote=preview)
        self.assertEqual(row["total"], preview["total"])
        self.assertEqual(row["created_by"], "test-admin")
        self.service.request_cancel("B2", "Bận", expected_version=1)
        self.service.resolve_cancel("B2", True, "Đồng ý", expected_version=2)
        self.assertEqual(self.store.read()["bookings"]["B2"]["history"][0]["actor"], "test-admin")

    def test_legacy_unknown_actor(self):
        row = self.book()
        row.pop("created_by")
        self.assertIsNone(DomainMapper.booking(row).ma_nguoi_dung)

    def test_departure_settings_atomic(self):
        self.book()
        before = self.store.read()
        with self.assertRaises(ValueError):
            self.service.update_departure_settings("D1", 1, 100, 10)
        self.assertEqual(self.store.read(), before)
        self.service.update_departure_settings("D1", 4, 100, 10)
        row = self.service.statistics()[0]
        self.assertEqual((row["capacity"], row["cost"]), (4, 120))


if __name__ == "__main__":
    unittest.main()
