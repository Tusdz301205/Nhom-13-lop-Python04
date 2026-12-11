"""Trạng thái sức chứa tính từ số khách hiệu lực, dùng chung cho các màn hình."""
from datetime import datetime
from config import CAPACITY_WARNING_PERCENT, CAPACITY_CRITICAL_PERCENT


def departure_state(row: dict, now: datetime) -> dict:
    """Kết hợp sức chứa với thời gian, mở bán và trạng thái Tour hiện hành."""
    capacity = row["capacity"]
    occupied = capacity - row["remaining"]
    if occupied >= capacity:
        level, label = "full", "Hết chỗ"
    elif occupied * 100 >= CAPACITY_CRITICAL_PERCENT * capacity:
        level, label = "critical", "Gần hết chỗ"
    elif occupied * 100 >= CAPACITY_WARNING_PERCENT * capacity:
        level, label = "warning", "Sắp đầy"
    else:
        level, label = "normal", "Bình thường"
    future = datetime.fromisoformat(row["starts_at"]) > now
    selling = row["status"] == "open" and row["tour_active"] and future
    if row["status"] == "cancelled":
        operational = "Đã hủy"
    elif not future:
        operational = "Đã khởi hành"
    elif not selling:
        operational = "Đóng bán"
    else:
        operational = "Mở bán" if level == "normal" else label
    return dict(capacity_level=level, capacity_label=label, occupancy=occupied / capacity,
                operational_label=operational, capacity_warning=selling and level != "normal",
                bookable=selling and row["remaining"] > 0)
