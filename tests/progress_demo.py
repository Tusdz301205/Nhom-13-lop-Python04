"""Chạy từ gốc repo bằng python -m tests.progress_demo và ghi minh chứng có thể tái lập."""
import json
import tempfile
from datetime import datetime
from pathlib import Path

from auth import Session
from demo import load_demo
from service import TourService
from storage import JsonStore, StorageError


def run(directory):
    results = []
    def check(label, inputs, expected, operation):
        try:
            value = operation()
            ok = value == expected
        except Exception as exc:
            value, ok = str(exc), False
        results.append(dict(id=f"TC{len(results) + 1:02}", chức_năng=label, input=inputs,
                            expected=str(expected), actual=str(value), status="PASS" if ok else "FAIL"))

    def rejected(operation):
        try:
            operation()
        except (ValueError, PermissionError) as exc:
            return str(exc)
        return "Đã chấp nhận"

    accounts = Session(directory / "accounts.json")
    accounts.setup_admin("admin", "matkhau-test")
    check("Đăng nhập", "admin, mật khẩu đúng", "Admin", lambda: accounts.login("admin", "matkhau-test"))
    accounts.create_user("nv", "matkhau-test")
    load_demo(directory)
    store = JsonStore(directory / "tours.json")
    service = TourService(store, accounts)
    tour = next(row for row in service.list_tours() if row["code"] == "T-HUE")
    check("Trùng mã", "Thêm lại T-HUE", "Mã tour đã tồn tại.", lambda: rejected(lambda: service.create_tour(**tour)))
    check("Thời lượng", "3 ngày, lịch chỉ có 2", "Lịch trình phải đủ số ngày của tour.",
          lambda: rejected(lambda: service.create_tour(**dict(tour, code="T2", days=3))))
    check("Tìm kiếm", "Huế, đúng ngày, 700.000–800.000", ["HUE01"], lambda: [
        d["code"] for d in service.search(store.read()["departures"]["HUE01"]["starts_at"][:10], "Huế", 700000, 800000)])
    contact = dict(name="Người liên hệ mẫu", email="demo@example.org", phone="0900000000")
    people = [dict(name="Khách A", birth_date="1990-01-01"),
              dict(name="Khách B", birth_date=datetime.now().date().isoformat())]
    service.update_capacity("HUE01", 2, reason="Giới hạn chỗ kiểm thử")
    accounts.login("nv", "matkhau-test")
    check("Phân quyền", "User mở bán", "Tài khoản chưa đăng nhập hoặc không có quyền thực hiện.",
          lambda: rejected(lambda: service.set_departure_open("HUE01", True)))
    check("Chốt giá", "2 vé + 2 bữa + 1 xe", 1580000, lambda:
          service.book("D01", "HUE01", contact, people, ["AN", "XE"])["total"])
    service = TourService(JsonStore(store.path), accounts)
    check("Đọc lại file", "Mở lại D01", 1580000, lambda: service.store.read()["bookings"]["D01"]["total"])
    check("Sức chứa", "Thêm một khách vào đợt đầy", "Không đủ chỗ.",
          lambda: rejected(lambda: service.book("D02", "HUE01", contact, people[:1])))
    service.request_cancel("D01", "Đổi kế hoạch", expected_version=1)
    check("Chờ duyệt", "D01 đang chờ hủy", 0, lambda: service.search()[0]["remaining"])
    accounts.login("admin", "matkhau-test")
    check("Doanh thu dự kiến", "Một đơn còn hiệu lực", 1580000, lambda: service.statistics()[0]["revenue"])
    check("Tỷ lệ lấp đầy", "2 khách / 2 chỗ", 1.0, lambda: service.statistics()[0]["occupancy"])
    service.resolve_cancel("D01", True, "Đã kiểm tra", expected_version=2)
    check("Giải phóng chỗ", "Duyệt hủy D01", 2, lambda: service.search()[0]["remaining"])
    check("Giữ khóa", "Hủy đơn cuối", True, lambda: store.read()["departures"]["HUE01"]["locked"])
    check("Loại đơn hủy", "D01 đã hủy", 0, lambda: service.statistics()[0]["revenue"])
    service.set_departure_open("HUE01", False)
    check("Đóng bán", "Đăng ký HUE01", "Tour hoặc đợt chưa mở bán.",
          lambda: rejected(lambda: service.book("D03", "HUE01", contact, people)))
    broken = JsonStore(directory / "broken.json")
    broken.path.write_text("{", encoding="utf8")
    def malformed():
        try:
            broken.read()
        except StorageError:
            return broken.path.read_text(encoding="utf8") == "{"
        return False
    check("Tệp lỗi", "JSON chỉ có dấu {", True, malformed)
    # Đợt thứ hai dùng chính sách mới. Đợt đầu tiên vẫn giữ giá đã khóa.
    tour["price_bands"][0]["price"] = 900000
    tour["price_bands"][1]["price"] = 710000
    service.save_tour(**tour)
    start = store.read()["departures"]["HUE01"]["starts_at"]
    service.create_departure("HUE02", "T-HUE", start, 4, service_codes=["AN"])
    service.set_departure_open("HUE02", True)
    check("Giá người lớn", "Trẻ em 900.000, người lớn 710.000", ["HUE02"],
          lambda: [r["code"] for r in service.search(destination="Huế", min_price=710000, max_price=710000)])
    check("Giá đợt đã khóa", "Sau khi sửa giá tour và hủy hết đơn", 750000,
          lambda: next(r["price"] for r in service.search() if r["code"] == "HUE01"))
    quote = service.quote("HUE02", people[:1], ["AN"])
    check("Xem trước giá", "1 vé người lớn 710.000 + 1 bữa ăn", 800000, lambda: quote["total"])
    check("Giữ chỗ sau xác nhận", "Chỉ xem trước, chưa ghi đơn", 4,
          lambda: next(r["remaining"] for r in service.search() if r["code"] == "HUE02"))
    check("Dịch vụ của đợt", "HUE02 chỉ áp dụng bữa ăn", ["AN"],
          lambda: [s["code"] for r in service.search() if r["code"] == "HUE02" for s in r["services"]])
    check("Xác nhận báo giá", "D04 cùng hành khách và dịch vụ", quote["total"],
          lambda: service.book("D04", "HUE02", contact, people[:1], ["AN"], expected_quote=quote)["total"])
    check("Phục hồi", "Khôi phục phiên bản ngay trước D04", True,
          lambda: store.restore_backup() is not None and "D04" not in store.read()["bookings"])
    return results


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        results = run(Path(temp))
    target = Path(__file__).resolve().parents[1] / "docs" / "test_cases.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf8")
    print(f"{sum(r['status'] == 'PASS' for r in results)}/{len(results)} PASS")
    raise SystemExit(any(r["status"] != "PASS" for r in results))
