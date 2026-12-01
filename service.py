"""Application services for the progress-release tour workflow.

All related records are changed inside one storage transaction. Departure
snapshots survive cancellation and later changes to the standard tour.
"""
from copy import deepcopy
from datetime import date, datetime, time
import re

from models.tour import Tour
from models.lich_trinh import LichTrinh
from models.hoat_dong_lich_trinh import HoatDongLichTrinh


def text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'{label} không được trống.')
    return value.strip()


def number(value, label, positive=False):
    if isinstance(value, bool) or not isinstance(value, int) or value < int(positive):
        raise ValueError(f'{label} phải là số nguyên {"dương" if positive else "không âm"}.')
    return value


class TourService:
    def __init__(self, store, session, now=None):
        self.store = store
        self.session = session
        self.now = now or datetime.now

    def _change(self, operation, admin=False):
        self.session.require(*(('Admin',) if admin else ('Admin', 'User')))
        try:
            return self.store.update(operation)
        except KeyError as exc:
            raise ValueError(f'Mã tham chiếu hoặc trường dữ liệu không tồn tại: {exc.args[0]}') from exc

    def _future(self, departure):
        if datetime.fromisoformat(departure['starts_at']) <= self.now():
            raise ValueError('Đợt đã khởi hành.')
        if departure['status'] == 'cancelled':
            raise ValueError('Đợt đã hủy.')

    @staticmethod
    def _occupied(state, code):
        return sum(len(b['passengers']) for b in state['bookings'].values()
                   if b['departure_code'] == code and b['status'] == 'confirmed')

    @staticmethod
    def _validate_tour(code, name, destination, days, price_bands, itinerary, services, active):
        Tour(code, name, destination, trang_thai=Tour.NGUNG_KINH_DOANH)
        number(days, 'Số ngày', True)
        if not isinstance(itinerary, list) or (active and len(itinerary) != days):
            raise ValueError('Lịch trình phải đủ số ngày của tour.')
        if itinerary and [d['day'] for d in itinerary] != list(range(1, len(itinerary) + 1)):
            raise ValueError('Ngày lịch trình phải liên tục từ 1.')
        if len(itinerary) > days:
            raise ValueError('Lịch trình vượt thời lượng tour.')
        schedule = LichTrinh(code + '-LT', code)
        for day in itinerary:
            if active and not day['activities']:
                raise ValueError('Mỗi ngày phải có hoạt động.')
            for index, item in enumerate(day['activities']):
                schedule.them_hoat_dong(HoatDongLichTrinh(
                    f"{day['day']}-{index}", schedule.ma_lich_trinh, day['day'],
                    time.fromisoformat(item['start']), time.fromisoformat(item['end']),
                    item['place'], item['description']))
        if active and not price_bands:
            raise ValueError('Phải khai báo bảng giá trước khi kích hoạt.')
        expected = 0
        for band in price_bands:
            number(band['min_age'], 'Tuổi nhỏ nhất')
            number(band['max_age'], 'Tuổi lớn nhất')
            number(band['price'], 'Giá vé')
            if band['min_age'] != expected or band['max_age'] < expected:
                raise ValueError('Nhóm tuổi phải liên tục, không giao nhau từ tuổi 0.')
            expected = band['max_age'] + 1
        codes = set()
        for item in services:
            code = text(item['code'], 'Mã dịch vụ')
            text(item['name'], 'Tên dịch vụ')
            number(item['price'], 'Giá dịch vụ')
            if code in codes or item['unit'] not in ('person', 'order'):
                raise ValueError('Dịch vụ trùng mã hoặc sai đơn vị.')
            codes.add(code)

    def save_tour(self, code, name, destination, days, price_bands, itinerary, services=None, active=False, _create=False):
        services = services or []
        try:
            self._validate_tour(code, name, destination, days, price_bands, itinerary, services, active)
        except (KeyError, TypeError, AttributeError) as exc:
            raise ValueError('Cấu trúc lịch trình, bảng giá hoặc dịch vụ không hợp lệ.') from exc
        record = dict(code=code, name=name, destination=destination, days=days,
                      price_bands=deepcopy(price_bands), itinerary=deepcopy(itinerary),
                      services=deepcopy(services), active=bool(active))
        def operation(state):
            if _create and code in state['tours']:
                raise ValueError('Mã tour đã tồn tại.')
            state['tours'][code] = record
            if not active:
                for dep in state['departures'].values():
                    if dep['tour_code'] == code and dep['status'] == 'open':
                        dep['status'] = 'closed'
            return deepcopy(record)
        return self._change(operation, True)

    def create_tour(self, *args, **kwargs):
        return self.save_tour(*args, **kwargs, _create=True)

    def set_tour_active(self, code, active):
        def operation(state):
            tour = state['tours'][code]
            self._validate_tour(tour['code'], tour['name'], tour['destination'], tour['days'],
                                tour['price_bands'], tour['itinerary'], tour['services'], active)
            tour['active'] = bool(active)
            if not active:
                for dep in state['departures'].values():
                    if dep['tour_code'] == code and dep['status'] == 'open':
                        dep['status'] = 'closed'
        return self._change(operation, True)

    def delete_tour(self, code):
        def operation(state):
            if any(d['tour_code'] == code for d in state['departures'].values()):
                raise ValueError('Tour có đợt khởi hành. Hãy ngừng kinh doanh.')
            del state['tours'][code]
        return self._change(operation, True)

    def create_departure(self, code, tour_code, starts_at, capacity, fixed_cost=0, per_person_cost=0):
        text(code, 'Mã đợt')
        number(capacity, 'Sức chứa', True)
        number(fixed_cost, 'Chi phí cố định')
        number(per_person_cost, 'Chi phí mỗi khách')
        parsed = datetime.fromisoformat(starts_at)
        if parsed.tzinfo is not None or parsed <= self.now():
            raise ValueError('Thời gian khởi hành phải ở tương lai, theo giờ địa phương.')
        def operation(state):
            if code in state['departures']:
                raise ValueError('Mã đợt đã tồn tại.')
            if tour_code not in state['tours']:
                raise ValueError('Tour không tồn tại.')
            record = dict(code=code, tour_code=tour_code, starts_at=parsed.isoformat(),
                          capacity=capacity, fixed_cost=fixed_cost, per_person_cost=per_person_cost,
                          status='closed', locked=False, snapshot=None)
            state['departures'][code] = record
            return deepcopy(record)
        return self._change(operation, True)

    def set_departure_open(self, code, opened):
        def operation(state):
            dep = state['departures'][code]
            self._future(dep)
            if opened and not state['tours'][dep['tour_code']]['active']:
                raise ValueError('Tour đang ngừng kinh doanh.')
            dep['status'] = 'open' if opened else 'closed'
        return self._change(operation, True)

    def update_capacity(self, code, capacity):
        number(capacity, 'Sức chứa', True)
        def operation(state):
            dep = state['departures'][code]
            self._future(dep)
            if capacity < self._occupied(state, code):
                raise ValueError('Sức chứa thấp hơn số khách đã đăng ký.')
            dep['capacity'] = capacity
        return self._change(operation, True)

    def book(self, code, departure_code, contact, passengers, service_codes=None):
        text(code, 'Mã đơn')
        text(contact.get('name'), 'Người liên hệ')
        if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', contact.get('email', '')):
            raise ValueError('Email không hợp lệ.')
        if not re.fullmatch(r'(?:0[35789]\d{8}|\+84[35789]\d{8})', contact.get('phone', '')):
            raise ValueError('Số điện thoại không hợp lệ.')
        if not isinstance(passengers, list) or not passengers:
            raise ValueError('Đơn phải có ít nhất một hành khách.')
        selected = service_codes or []
        if len(set(selected)) != len(selected):
            raise ValueError('Dịch vụ bị chọn trùng.')
        def operation(state):
            if code in state['bookings']:
                raise ValueError('Mã đơn đã tồn tại.')
            dep = state['departures'][departure_code]
            self._future(dep)
            standard = state['tours'][dep['tour_code']]
            if not standard['active'] or dep['status'] != 'open':
                raise ValueError('Tour hoặc đợt chưa mở bán.')
            if len(passengers) + self._occupied(state, departure_code) > dep['capacity']:
                raise ValueError('Không đủ chỗ.')
            snapshot = deepcopy(dep['snapshot'] or standard)
            on = datetime.fromisoformat(dep['starts_at']).date()
            priced = []
            for person in passengers:
                text(person.get('name'), 'Tên hành khách')
                birth = date.fromisoformat(person['birth_date'])
                age = on.year - birth.year - ((on.month, on.day) < (birth.month, birth.day))
                band = next((b for b in snapshot['price_bands'] if b['min_age'] <= age <= b['max_age']), None)
                if birth > self.now().date() or band is None:
                    raise ValueError('Ngày sinh hoặc nhóm tuổi chưa có giá hợp lệ.')
                priced.append(dict(name=person['name'], birth_date=birth.isoformat(), age=age, price=band['price']))
            services = {s['code']: s for s in snapshot['services']}
            if any(c not in services for c in selected):
                raise ValueError('Dịch vụ không áp dụng cho đợt.')
            service_lines = []
            for selected_code in selected:
                item = deepcopy(services[selected_code])
                item['quantity'] = len(priced) if item['unit'] == 'person' else 1
                item['total'] = item['price'] * item['quantity']
                service_lines.append(item)
            record = dict(code=code, departure_code=departure_code, contact=deepcopy(contact),
                          passengers=priced, services=service_lines, status='confirmed',
                          cancel_request=None, history=[], total=sum(p['price'] for p in priced)
                          + sum(s['total'] for s in service_lines))
            state['bookings'][code] = record
            dep['snapshot'] = snapshot
            dep['locked'] = True
            return deepcopy(record)
        return self._change(operation)

    def request_cancel(self, booking_code, reason):
        text(reason, 'Lý do')
        def operation(state):
            booking = state['bookings'][booking_code]
            self._future(state['departures'][booking['departure_code']])
            if booking['status'] != 'confirmed' or booking['cancel_request'] is not None:
                raise ValueError('Đơn sai trạng thái hoặc đã có yêu cầu hủy.')
            booking['cancel_request'] = reason
        return self._change(operation)

    def resolve_cancel(self, booking_code, approve, reason):
        text(reason, 'Lý do xử lý')
        def operation(state):
            booking = state['bookings'][booking_code]
            self._future(state['departures'][booking['departure_code']])
            if booking['status'] != 'confirmed' or booking['cancel_request'] is None:
                raise ValueError('Đơn chưa có yêu cầu chờ duyệt.')
            booking['history'].append(dict(action='cancel_approved' if approve else 'cancel_rejected',
                                           reason=reason, request=booking['cancel_request'], at=self.now().isoformat()))
            booking['cancel_request'] = None
            if approve:
                booking['status'] = 'cancelled'
        return self._change(operation, True)

    def cancel_departure(self, code, reason):
        text(reason, 'Lý do')
        def operation(state):
            dep = state['departures'][code]
            self._future(dep)
            dep['status'] = 'cancelled'
            for booking in state['bookings'].values():
                if booking['departure_code'] == code and booking['status'] == 'confirmed':
                    booking['status'] = 'cancelled'
                    booking['cancel_request'] = None
                    booking['history'].append(dict(action='departure_cancelled', reason=reason, at=self.now().isoformat()))
        return self._change(operation, True)

    def search(self, day='', destination='', min_price=0, max_price=None):
        # Search price is the highest published age-band fare, excluding extras.
        self.session.require('Admin', 'User')
        number(min_price, 'Giá tối thiểu')
        if max_price is not None:
            number(max_price, 'Giá tối đa')
            if max_price < min_price:
                raise ValueError('Khoảng giá không hợp lệ.')
        if day:
            date.fromisoformat(day)
        state = self.store.read()
        results = []
        for dep in state['departures'].values():
            tour = dep['snapshot'] or state['tours'][dep['tour_code']]
            price = max((b['price'] for b in tour['price_bands']), default=0)
            if day and dep['starts_at'][:10] != day:
                continue
            if destination.casefold() not in tour['destination'].casefold():
                continue
            if price < min_price or (max_price is not None and price > max_price):
                continue
            results.append(dict(deepcopy(dep), tour_name=tour['name'], destination=tour['destination'],
                                remaining=dep['capacity'] - self._occupied(state, dep['code']), price=price))
        return sorted(results, key=lambda d: (d['starts_at'], d['code']))

    def statistics(self, month='', day=''):
        self.session.require('Admin')
        if month:
            datetime.strptime(month, '%Y-%m')
        if day:
            date.fromisoformat(day)
        state = self.store.read()
        rows = []
        for dep in state['departures'].values():
            if dep['status'] == 'cancelled' or not dep['starts_at'].startswith(month) or (day and dep['starts_at'][:10] != day):
                continue
            count = self._occupied(state, dep['code'])
            revenue = sum(b['total'] for b in state['bookings'].values()
                          if b['departure_code'] == dep['code'] and b['status'] == 'confirmed')
            rows.append(dict(code=dep['code'], passengers=count, capacity=dep['capacity'],
                             occupancy=count / dep['capacity'], revenue=revenue,
                             cost=dep['fixed_cost'] + dep['per_person_cost'] * count))
        return rows


    def list_tours(self):
        self.session.require('Admin', 'User')
        return list(self.store.read()['tours'].values())

    def list_bookings(self):
        self.session.require('Admin', 'User')
        return list(self.store.read()['bookings'].values())

    def amend_booking(self, code, add_passengers=None, add_service_codes=None,
                      remove_passenger_indices=None, remove_service_codes=None, reason=''):
        """Supplement before departure. Reductions require Admin and an audit reason.

        Passenger indices are zero-based within the current booking. Pending
        cancellation prevents amendments until an Admin resolves the request.
        """
        additions = add_passengers or []
        new_services = add_service_codes or []
        removals = remove_passenger_indices or []
        removed_services = remove_service_codes or []
        reducing = bool(removals or removed_services)
        if reducing:
            text(reason, 'Lý do giảm khách/dịch vụ')
        if len(set(removals)) != len(removals) or len(set(new_services)) != len(new_services):
            raise ValueError('Danh sách thay đổi có giá trị trùng.')
        if not (additions or new_services or reducing):
            raise ValueError('Chưa có thay đổi.')
        def operation(state):
            booking = state['bookings'][code]
            dep = state['departures'][booking['departure_code']]
            self._future(dep)
            if booking['status'] != 'confirmed' or booking['cancel_request'] is not None:
                raise ValueError('Đơn đã hủy hoặc đang chờ duyệt hủy.')
            if additions or new_services:
                if dep['status'] != 'open' or not state['tours'][dep['tour_code']]['active']:
                    raise ValueError('Tour hoặc đợt chưa mở bán để bổ sung.')
            if any(type(i) is not int or i < 0 or i >= len(booking['passengers']) for i in removals):
                raise ValueError('Vị trí hành khách cần giảm không hợp lệ.')
            people = [deepcopy(p) for i, p in enumerate(booking['passengers']) if i not in removals]
            snapshot = dep['snapshot']
            on = datetime.fromisoformat(dep['starts_at']).date()
            for person in additions:
                text(person.get('name'), 'Tên hành khách')
                birth = date.fromisoformat(person['birth_date'])
                age = on.year - birth.year - ((on.month, on.day) < (birth.month, birth.day))
                band = next((b for b in snapshot['price_bands'] if b['min_age'] <= age <= b['max_age']), None)
                if birth > self.now().date() or band is None:
                    raise ValueError('Ngày sinh hoặc nhóm tuổi chưa có giá hợp lệ.')
                people.append(dict(name=person['name'], birth_date=birth.isoformat(), age=age, price=band['price']))
            if not people:
                raise ValueError('Đơn phải còn ít nhất một hành khách. Hãy dùng yêu cầu hủy.')
            occupied = self._occupied(state, dep['code']) - len(booking['passengers']) + len(people)
            if occupied > dep['capacity']:
                raise ValueError('Không đủ chỗ khi bổ sung khách.')
            current = {s['code']: deepcopy(s) for s in booking['services']}
            if any(c not in current for c in removed_services):
                raise ValueError('Dịch vụ cần giảm chưa có trong đơn.')
            for removed in removed_services:
                del current[removed]
            available = {s['code']: s for s in snapshot['services']}
            for selected in new_services:
                if selected not in available or selected in current or selected in removed_services:
                    raise ValueError('Dịch vụ bổ sung không hợp lệ hoặc đã có trong đơn.')
                current[selected] = deepcopy(available[selected])
            for item in current.values():
                item['quantity'] = len(people) if item['unit'] == 'person' else 1
                item['total'] = item['quantity'] * item['price']
            before = deepcopy(booking)
            booking['passengers'] = people
            booking['services'] = list(current.values())
            booking['total'] = sum(p['price'] for p in people) + sum(s['total'] for s in current.values())
            booking['history'].append(dict(action='amended', reason=reason, at=self.now().isoformat(),
                                           previous_passengers=before['passengers'], previous_services=before['services'],
                                           previous_total=before['total']))
            return deepcopy(booking)
        return self._change(operation, reducing)
