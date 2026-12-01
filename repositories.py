"""Explicit domain/JSON mapping preserving the V1 on-disk schema."""
from datetime import datetime, timedelta
from decimal import Decimal
from models.pricing import adult_fare

from models.dat_tour import DatTour
from models.dot_khoi_hanh import DotKhoiHanh
from models.hanh_khach import HanhKhach
from models.dich_vu import DichVu
from models.dich_vu_dat_tour import DichVuDatTour


class DomainMapper:
    @staticmethod
    def departure(record, tour):
        start = datetime.fromisoformat(record['starts_at'])
        # Domain expects an end timestamp. A duration in days spans that many days.
        try:
            price = Decimal(adult_fare(tour['price_bands']))
        except ValueError:
            price = None
        return DotKhoiHanh(record['code'], record['tour_code'], start,
                           start + timedelta(days=tour['days']), price,
                           record['capacity'], {'open': DotKhoiHanh.MO_BAN,
                           'closed': DotKhoiHanh.DONG_BAN, 'cancelled': DotKhoiHanh.DA_HUY}[record['status']], cho_phep_thieu_gia=True)

    @staticmethod
    def passenger(record, booking_code, index):
        return HanhKhach(f'{booking_code}-{index}', booking_code, record['name'])

    @staticmethod
    def service(record):
        return DichVu(record['code'], record['name'], Decimal(record['price']),
                       DichVu.NGUOI if record['unit'] == 'person' else DichVu.GOI)

    @staticmethod
    def service_line(record, booking_code):
        return DichVuDatTour(booking_code, record['code'], record['quantity'], Decimal(record['price']))

    @staticmethod
    def booking(record):
        # Explicit passenger fares drive V2 totals, including free tickets.
        # The flat fare remains zero when that policy is supplied.
        return DatTour(record['code'], record.get('created_by'), record['departure_code'],
                       datetime.fromisoformat(record['created_at']) if record.get('created_at') else None,
                       len(record['passengers']), Decimal('0'),
                       DatTour.DA_HUY if record['status'] == 'cancelled' else DatTour.DA_XAC_NHAN,
                       danh_sach_dich_vu=[DomainMapper.service_line(s, record['code']) for s in record['services']],
                       gia_ve_hanh_khach=[Decimal(p['price']) for p in record['passengers']],
                       cho_phep_thieu_ngay=True, cho_phep_thieu_nguoi=True)

    @staticmethod
    def total(record):
        return int(DomainMapper.booking(record).tong_tien)
