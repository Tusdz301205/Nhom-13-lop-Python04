"""Validate itinerary days, activities, pricing bands and service catalog."""

from datetime import time
from models.tour import Tour
from models.lich_trinh import LichTrinh
from models.hoat_dong_lich_trinh import HoatDongLichTrinh

from services.base import ServiceBase, text, number


class LichTrinhService(ServiceBase):
    @staticmethod
    def _validate_tour(code, name, destination, days, price_bands, itinerary, services, active):
        Tour(code, name, destination, trang_thai=Tour.NGUNG_KINH_DOANH)
        number(days, "Số ngày", True)
        if not isinstance(itinerary, list) or (active and len(itinerary) != days):
            raise ValueError("Lịch trình phải đủ số ngày của tour.")
        if itinerary and [d["day"] for d in itinerary] != list(range(1, len(itinerary) + 1)):
            raise ValueError("Ngày lịch trình phải liên tục từ 1.")
        if len(itinerary) > days:
            raise ValueError("Lịch trình vượt thời lượng tour.")
        schedule = LichTrinh(code + "-LT", code)
        for day in itinerary:
            if active and not day["activities"]:
                raise ValueError("Mỗi ngày phải có hoạt động.")
            for index, item in enumerate(day["activities"]):
                schedule.them_hoat_dong(
                    HoatDongLichTrinh(
                        f"{day['day']}-{index}",
                        schedule.ma_lich_trinh,
                        day["day"],
                        time.fromisoformat(item["start"]),
                        time.fromisoformat(item["end"]),
                        item["place"],
                        item["description"],
                    )
                )
        if active and not price_bands:
            raise ValueError("Phải khai báo bảng giá trước khi kích hoạt.")
        flags = [b.get("is_adult") for b in price_bands if "is_adult" in b]
        if flags and (any(type(flag) is not bool for flag in flags) or sum(flags) != 1):
            raise ValueError("Phải chỉ định đúng một nhóm giá người lớn.")
        expected = 0
        for band in price_bands:
            number(band["min_age"], "Tuổi nhỏ nhất")
            number(band["max_age"], "Tuổi lớn nhất")
            number(band["price"], "Giá vé")
            if band["min_age"] != expected or band["max_age"] < expected:
                raise ValueError("Nhóm tuổi phải liên tục, không giao nhau từ tuổi 0.")
            expected = band["max_age"] + 1
        if active:
            ServiceBase._adult_price(price_bands)
        codes = set()
        for item in services:
            code = text(item["code"], "Mã dịch vụ")
            text(item["name"], "Tên dịch vụ")
            number(item["price"], "Giá dịch vụ")
            if code in codes or item["unit"] not in ("person", "order"):
                raise ValueError("Dịch vụ trùng mã hoặc sai đơn vị.")
            codes.add(code)
