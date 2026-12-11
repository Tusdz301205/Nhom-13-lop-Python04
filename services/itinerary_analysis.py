"""Phân tích thứ tự thời gian và gợi ý kiểm tra nhịp độ của một ngày."""
from copy import deepcopy
from datetime import time

from models.hoat_dong_lich_trinh import HoatDongLichTrinh

# Các mốc chỉ giúp người điều hành rà soát chuyển tiếp, nghỉ dài và mật độ.
# Chúng không đại diện cho thời gian di chuyển giữa các điểm.
ITINERARY_REVIEW_RULES = {
    "min_break_minutes": 15,
    "long_gap_minutes": 180,
    "min_activities": 2,
    "max_activities": 8,
}


def _seconds(value: time) -> float:
    return value.hour * 3600 + value.minute * 60 + value.second + value.microsecond / 1_000_000


def analyze_day(tour: dict, day: int) -> dict:
    """Chỉ đề xuất đổi thứ tự; giữ mọi giờ, địa điểm và nội dung đã nhập."""
    record = next((row for row in tour["itinerary"] if row["day"] == day), None)
    before = deepcopy(record["activities"]) if record else []
    warnings = []
    if not record:
        warnings.append("Ngày đã chọn chưa có dữ liệu lịch trình.")
    elif not before:
        warnings.append("Ngày đã chọn chưa có hoạt động.")
    count = len(before)
    rules = ITINERARY_REVIEW_RULES
    if before and not rules["min_activities"] <= count <= rules["max_activities"]:
        warnings.append(f"Ngày có {count} hoạt động, ngoài khoảng tham khảo {rules['min_activities']}–{rules['max_activities']}. Hãy kiểm tra nhịp độ theo mục tiêu Tour.")
    parsed = []
    safe = bool(before)
    for index, activity in enumerate(before):
        try:
            start, end = time.fromisoformat(activity["start"]), time.fromisoformat(activity["end"])
            HoatDongLichTrinh(str(index), "analysis", day, start, end, activity["place"], activity["description"])
            parsed.append((start, end, index, activity))
        except (ValueError, KeyError, TypeError) as exc:
            warnings.append(f"Hoạt động {index + 1} không hợp lệ: {exc}")
            safe = False
    ordered = sorted(parsed, key=lambda row: (row[0], row[1], row[2]))
    last_end = None
    for start, end, index, activity in ordered:
        if last_end is not None:
            gap = _seconds(start) - _seconds(last_end)
            if gap < 0:
                warnings.append(f"Hoạt động {index + 1} ({activity['place']}) trùng giờ hoạt động trước.")
                safe = False
            elif gap < rules["min_break_minutes"] * 60:
                warnings.append(f"Trước hoạt động {index + 1} có {gap / 60:g} phút chuyển tiếp. Kiểm tra nhu cầu nghỉ và di chuyển thực tế.")
            elif gap > rules["long_gap_minutes"] * 60:
                warnings.append(f"Trước hoạt động {index + 1} có khoảng trống {gap / 60:g} phút. Có thể là thời gian nghỉ chủ ý, cần người điều hành xác nhận.")
        last_end = max(last_end, end) if last_end is not None else end
    after = [deepcopy(row[3]) for row in ordered] if safe else deepcopy(before)
    changed = safe and after != before
    if changed:
        warnings.append("Thứ tự lưu hiện tại chưa theo giờ bắt đầu. Có thể sắp tăng dần và giữ nguyên các khung giờ.")
    return dict(day=day, before=before, after=after, warnings=warnings,
                can_apply=bool(changed), count=count,
                summary="Có đề xuất sắp theo giờ." if changed else
                        "Cần sửa dữ liệu trước khi tạo đề xuất." if not safe else
                        "Thứ tự hiện tại đã theo giờ.",
                route_note="Hoạt động chưa có tọa độ và thời gian di chuyển để phân tích tuyến. Phạm vi hiện tại là thời gian và thứ tự.")
