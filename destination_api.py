"""Nguồn địa danh công khai cho đồ án, tách biệt khỏi đặt tour."""
import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from models.diem_den import DiemDen

ENDPOINT = "https://geocoding-api.open-meteo.com/v1/search"
SOURCE_PAGE = "https://open-meteo.com/en/docs/geocoding-api"
GEONAMES_PAGE = "https://www.geonames.org"
LIMIT = 256 * 1024
TIMEOUT = 6


def _clean(value):
    return " ".join(value.split()) if isinstance(value, str) else ""


def search_destinations(query):
    """Chỉ gửi tên điểm đến, trả dữ liệu sạch và số dòng không dùng được."""
    query = _clean(query)
    if not 2 <= len(query) <= 100:
        raise ValueError("Nhập tên địa danh từ 2 đến 100 ký tự.")
    url = ENDPOINT + "?" + urlencode(dict(
        name=query, countryCode="VN", language="vi", format="json", count=12,
    ))
    request = Request(url, headers={"Accept": "application/json", "User-Agent": "MyProject-Tour19/1.0"})
    try:
        with urlopen(request, timeout=TIMEOUT) as response:
            raw = response.read(LIMIT + 1)
    except HTTPError as exc:
        if exc.code == 429:
            raise ValueError("Nguồn đang giới hạn số lượt gọi. Hãy thử lại sau.") from None
        raise ValueError(f"Nguồn Open-Meteo trả lỗi HTTP {exc.code}.") from None
    except (TimeoutError, URLError, OSError) as exc:
        if isinstance(exc, TimeoutError) or isinstance(getattr(exc, "reason", None), TimeoutError):
            raise ValueError("Tra cứu quá thời gian chờ. Hãy thử lại.") from None
        raise ValueError("Không kết nối được Open-Meteo. Kiểm tra mạng và thử lại.") from None
    if len(raw) > LIMIT:
        raise ValueError("Phản hồi vượt kích thước cho phép.")
    try:
        data = json.loads(raw)
    except (UnicodeError, ValueError):
        raise ValueError("Phản hồi từ Open-Meteo không phải JSON hợp lệ.") from None
    if not isinstance(data, dict) or data.get("error"):
        raise ValueError("Nguồn không trả kết quả tra cứu hợp lệ.")
    results = data.get("results", [])
    if not isinstance(results, list):
        raise ValueError("Danh sách địa danh trả về không hợp lệ.")

    rows, seen, skipped = [], set(), 0
    for row in results:
        if isinstance(row, dict):
            ident, name, province = row.get("id"), _clean(row.get("name")), _clean(row.get("admin1"))
            if row.get("country_code") == "VN" and type(ident) is int and 0 < ident <= 999999999:
                if ident in seen:
                    skipped += 1
                    continue
                try:
                    place = DiemDen(f"GEO-{ident}", name, province,
                                    vi_do=row.get("latitude"), kinh_do=row.get("longitude"))
                    lat, lon = place.vi_do, place.kinh_do
                    if not name or not province or lat is None or len(name) > 100 or len(province) > 100:
                        raise ValueError
                except ValueError:
                    pass
                else:
                    seen.add(ident)
                    rows.append(dict(
                        code=f"GEO-{ident}", name=name, province=province,
                        description=f"Tọa độ tham khảo: {lat:.5f}, {lon:.5f}. "
                                    f"Nguồn: GeoNames (ID {ident}) qua Open-Meteo API; dữ liệu đã chuẩn hóa.",
                    ))
                    continue
        skipped += 1
    return rows, skipped
