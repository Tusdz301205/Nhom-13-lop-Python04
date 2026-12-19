"""Price policy shared by JSON mapping and application workflows."""
from datetime import date


MIN_REPRESENTATIVE_AGE = 18


def passenger_age_label(age: int) -> str:
    return "Dưới 1 tuổi" if age == 0 else f"{age} tuổi"


class FarePolicy:
    """Trả về tuổi dùng tính vé và đơn giá cho một hành khách."""

    def ticket(self, person: dict) -> tuple[int, int]:
        raise NotImplementedError


class AgeBandFarePolicy(FarePolicy):
    def __init__(self, bands: list, departure: date, today: date):
        self.bands = bands
        self.departure = departure
        self.today = today

    def ticket(self, person: dict) -> tuple[int, int]:
        birth = date.fromisoformat(person["birth_date"])
        on = self.departure
        age = on.year - birth.year - ((on.month, on.day) < (birth.month, birth.day))
        price = fare_for_age(self.bands, age)
        if birth > self.today or price is None or price < 0:
            raise ValueError("Ngày sinh hoặc nhóm tuổi chưa có giá hợp lệ.")
        return age, price


class ConfirmedFarePolicy(FarePolicy):
    def ticket(self, person: dict) -> tuple[int, int]:
        # Chỉ dùng bản ghi đọc từ đơn dưới khóa, kể cả khi đợt đã dời ngày.
        if type(person["price"]) is not int or person["price"] < 0:
            raise ValueError("Giá đã xác nhận không hợp lệ.")
        return person["age"], person["price"]


def priced_tickets(people: list, policy: FarePolicy) -> list:
    result = []
    for person in people:
        age, price = policy.ticket(person)
        result.append(dict(person, age=age, price=price))
    return result


# Danh mục lưu mốc 130 cho nhóm người lớn cuối thay vì một giá trị vô hạn.
_OPEN_ADULT_MAX = 130


def is_open_ended_band(bands, band):
    """Chỉ mở mốc quy ước của nhóm người lớn cuối; giữ nguyên các khoảng khác."""
    if not bands or band != bands[-1] or band["max_age"] != _OPEN_ADULT_MAX:
        return False
    if any("is_adult" in entry for entry in bands):
        return band.get("is_adult") is True
    # Dữ liệu cũ không có cờ: adult_fare cũng xác định nhóm người lớn bằng tuổi 18.
    return band["min_age"] <= 18 <= band["max_age"]


def age_band_label(bands, band):
    if is_open_ended_band(bands, band):
        return f"Từ {band['min_age']} tuổi trở lên"
    return f"{band['min_age']}–{band['max_age']} tuổi"


def fare_for_age(bands, age):
    """Return the fare in the first matching age band, including a zero fare."""
    for band in bands:
        if band["min_age"] <= age and (age <= band["max_age"] or is_open_ended_band(bands, band)):
            return band["price"]
    return None


def adult_fare(bands):
    flagged = [band for band in bands if band.get('is_adult') is True]
    if len(flagged) == 1:
        return flagged[0]['price']
    if len(flagged) > 1:
        raise ValueError('Chỉ được có một nhóm giá người lớn.')
    price = fare_for_age(bands, 18)
    if price is None:
        raise ValueError('Chưa khai báo nhóm giá người lớn.')
    return price
