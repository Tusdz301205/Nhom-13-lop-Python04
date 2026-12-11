"""Price policy shared by JSON mapping and application workflows."""
from datetime import date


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


def fare_for_age(bands, age):
    """Return the fare in the first matching age band, including a zero fare."""
    return next((band["price"] for band in bands if band["min_age"] <= age <= band["max_age"]), None)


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
