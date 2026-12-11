from copy import deepcopy
from datetime import datetime
import unittest
from service import TourService


class MemoryStore:
    def __init__(self):
        self.state = dict(tours={}, departures={}, bookings={})

    def read(self):
        return deepcopy(self.state)

    def update(self, operation):
        working = deepcopy(self.state)
        result = operation(working)
        self.state = working
        return result


class Session:
    role = 'Admin'

    def require(self, *roles):
        if self.role not in roles:
            raise PermissionError('Không có quyền.')


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.store = MemoryStore()
        self.session = Session()
        self.service = TourService(self.store, self.session, lambda: datetime(2026, 12, 1))
        self.tour = dict(code='T1', name='Tour thử', destination='Huế', days=1,
                         price_bands=[dict(min_age=0, max_age=11, price=50), dict(min_age=12, max_age=120, price=100)],
                         itinerary=[dict(day=1, activities=[dict(start='08:00', end='10:00', place='Huế', description='Tham quan')])],
                         services=[dict(code='S1', name='Ăn', price=10, unit='person'), dict(code='S2', name='Xe', price=20, unit='order')], active=True)
        self.tour = self.service.create_tour(**self.tour)
        self.service.create_departure('D1', 'T1', '2027-01-01T08:00', 2, 40, 5)
        self.service.set_departure_open('D1', True)
        self.contact = dict(name='Người liên hệ', email='test@example.com', phone='0912345678')
        self.people = [dict(name='A', birth_date='2000-01-01'), dict(name='B', birth_date='2020-01-01')]

    def book(self, code='B1', people=None):
        return self.service.book(code, 'D1', self.contact, people or self.people, ['S1', 'S2'])

    def test_duplicate_tour(self):
        with self.assertRaises(ValueError):
            self.service.create_tour(**self.tour)

    def test_bad_days(self):
        self.tour['days'] = 2
        with self.assertRaises(ValueError):
            self.service.save_tour(**self.tour)

    def test_overlap(self):
        self.tour['itinerary'][0]['activities'] *= 2
        with self.assertRaises(ValueError):
            self.service.save_tour(**self.tour)

    def test_booking_price_age_and_services(self):
        self.assertEqual(self.book()['total'], 190)
        self.assertEqual(self.service.search()[0]['remaining'], 0)

    def test_over_capacity_atomic(self):
        self.book()
        before = self.store.read()
        with self.assertRaises(ValueError):
            self.book('B2')
        self.assertEqual(before, self.store.read())

    def test_closed_sale(self):
        self.service.set_departure_open('D1', False)
        with self.assertRaises(ValueError):
            self.book()

    def test_pending_cancel_occupies_and_counts(self):
        self.book()
        self.service.request_cancel('B1', 'Bận', expected_version=1)
        self.assertEqual(self.service.search()[0]['remaining'], 0)
        self.assertEqual(self.service.statistics()[0]['revenue'], 190)

    def test_cancel_releases_and_keeps_lock(self):
        self.book()
        self.service.request_cancel('B1', 'Bận', expected_version=1)
        self.service.resolve_cancel('B1', True, 'Đồng ý', expected_version=2)
        self.assertEqual(self.service.search()[0]['remaining'], 2)
        self.assertEqual(self.service.statistics()[0]['revenue'], 0)
        self.assertTrue(self.store.read()['departures']['D1']['locked'])

    def test_snapshot_keeps_original_prices(self):
        self.book(people=self.people[:1])
        self.tour['price_bands'][1]['price'] = 900
        self.service.save_tour(**self.tour)
        self.assertEqual(self.book('B2', self.people[:1])['total'], 130)

    def test_permission_at_service(self):
        self.session.role = 'User'
        with self.assertRaises(PermissionError):
            self.service.set_departure_open('D1', False)
        with self.assertRaises(PermissionError):
            self.service.statistics()
        self.book()

    def test_search_three_filters(self):
        self.assertEqual(len(self.service.search('2027-01-01', 'huẾ', 99, 101)), 1)
        self.assertEqual(self.service.search('2027-01-02'), [])

    def test_stats_departure_month_and_cost(self):
        self.book()
        self.assertEqual(self.service.statistics('2026-12'), [])
        row = self.service.statistics('2027-01')[0]
        self.assertEqual((row['occupancy'], row['cost']), (1, 50))

    def test_cancel_departure_cascades(self):
        self.book()
        self.service.cancel_departure('D1', 'Bão')
        self.assertEqual(self.service.statistics(), [])
        self.assertEqual(self.store.read()['bookings']['B1']['status'], 'cancelled')
        with self.assertRaises(ValueError):
            self.service.set_departure_open('D1', True)

    def test_capacity_floor(self):
        self.book()
        with self.assertRaises(ValueError):
            self.service.update_capacity('D1', 1)

    def test_stop_and_reactivate_requires_reopen(self):
        self.service.set_tour_active('T1', False)
        self.service.set_tour_active('T1', True)
        with self.assertRaises(ValueError):
            self.book()

    def test_regex(self):
        self.contact['phone'] = 'abc'
        with self.assertRaises(ValueError):
            self.book()

    def test_delete_related_tour(self):
        with self.assertRaises(ValueError):
            self.service.delete_tour('T1')

    def test_departed_booking(self):
        self.service.now = lambda: datetime(2027, 1, 1, 8)
        with self.assertRaises(ValueError):
            self.book()



class JsonIntegrationTests(ServiceTests):
    """Run the same acceptance cases through actual atomic JSON persistence."""
    def setUp(self):
        import tempfile
        from pathlib import Path
        from storage import JsonStore
        super().setUp()
        self.temp = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1])
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'app.json'
        real_store = JsonStore(self.path)
        initial = self.store.read()
        real_store.update(lambda state: state.update(initial))
        self.store = real_store
        self.service.store = real_store

    def test_reopen_booking_and_snapshot(self):
        from storage import JsonStore
        original = self.book()
        reopened = JsonStore(self.path).read()
        self.assertEqual(reopened['bookings']['B1'], original)
        self.assertTrue(reopened['departures']['D1']['locked'])
        self.assertEqual(reopened['departures']['D1']['snapshot']['price_bands'], self.tour['price_bands'])



class AmendmentTests(unittest.TestCase):
    setUp = ServiceTests.setUp
    book = ServiceTests.book

    def test_supplement_reprices_person_services(self):
        self.book(people=self.people[:1])
        row = self.service.amend_booking('B1', add_passengers=self.people[1:], expected_version=1)
        self.assertEqual(row['total'], 190)
        self.assertEqual(row['services'][0]['quantity'], 2)

    def test_reduction_admin_reason_and_price(self):
        self.book()
        self.session.role = 'User'
        with self.assertRaises(PermissionError):
            self.service.amend_booking('B1', remove_passenger_indices=[1], reason='Bận', expected_version=1)
        self.session.role = 'Admin'
        row = self.service.amend_booking('B1', remove_passenger_indices=[1], reason='Bận', expected_version=1)
        self.assertEqual(row['total'], 130)
        self.assertEqual(row['history'][0]['previous_total'], 190)

    def test_pending_prevents_changes(self):
        self.book()
        self.service.request_cancel('B1', 'Bận', expected_version=1)
        with self.assertRaises(ValueError):
            self.service.amend_booking('B1', remove_service_codes=['S1'], reason='Bận', expected_version=2)

    def test_day_stat_filter(self):
        self.book()
        self.assertEqual(self.service.statistics(day='2027-01-02'), [])
        self.assertEqual(self.service.statistics(day='2027-01-01')[0]['revenue'], 190)

    def test_unknown_code_clear_error(self):
        with self.assertRaises(ValueError):
            self.service.update_capacity('missing', 5)

    def test_malformed_itinerary(self):
        self.tour['itinerary'] = [{}]
        with self.assertRaises(ValueError):
            self.service.save_tour(**self.tour)

if __name__ == '__main__':
    unittest.main()
