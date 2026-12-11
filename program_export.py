"""Định dạng chương trình Tour thành HTML UTF-8 có thể mở và in."""
from html import escape
from datetime import time
import os
from pathlib import Path
import tempfile

from models.pricing import age_band_label


def render_program(program: dict) -> str:
    """Chỉ xuất nội dung có trong Tour hoặc snapshot đã chọn."""
    tour = program["tour"]
    sections = [
        "<!doctype html><html lang=\"vi\"><head><meta charset=\"utf-8\">",
        f"<title>{escape(tour['name'])}</title>",
        "<style>body{font:16px Arial,sans-serif;line-height:1.5;color:#2D2A26;max-width:960px;margin:32px auto;padding:0 20px}"
        "h1,h2{color:#344C42}table{border-collapse:collapse;width:100%;margin:12px 0 24px}"
        "th,td{border:1px solid #DDD8CE;padding:8px;text-align:left;vertical-align:top;overflow-wrap:anywhere}"
        "th{background:#F5F0E8}p,td{white-space:pre-line}@media print{body{margin:0;max-width:none}"
        "h2{break-after:avoid}tr{break-inside:avoid}}</style></head><body>",
        f"<h1>{escape(tour['name'])}</h1>",
        f"<p>Mã Tour {escape(tour['code'])}\nĐiểm đến {escape(tour['destination'])}\nThời lượng {tour['days']} ngày</p>",
    ]
    if tour.get("description"):
        sections.append(f"<p>{escape(tour['description'])}</p>")
    departure = program.get("departure")
    if departure:
        source = "Giá và chương trình đã khóa theo đợt" if departure["locked"] else "Giá và chương trình tham khảo hiện tại"
        sections.append(f"<p>Mã đợt {escape(departure['code'])}\nKhởi hành {escape(departure['starts_at'])}\n{source}</p>")
    else:
        sections.append("<p>Giá và chương trình tham khảo của Tour.</p>")
    sections.append("<h2>Bảng giá vé tham khảo</h2><table><thead><tr><th>Nhóm tuổi</th><th>Giá vé (VND)</th></tr></thead><tbody>")
    for band in tour["price_bands"]:
        label = age_band_label(tour["price_bands"], band)
        price = "Miễn phí" if band["price"] == 0 else f"{band['price']:,}"
        sections.append(f"<tr><td>{escape(label)}</td><td>{price}</td></tr>")
    sections.append("</tbody></table>")
    if tour["services"]:
        sections.append("<h2>Dịch vụ có thể lựa chọn</h2><table><thead><tr><th>Dịch vụ</th><th>Đơn giá (VND)</th><th>Đơn vị</th></tr></thead><tbody>")
        for service in tour["services"]:
            unit = "Theo người" if service["unit"] == "person" else "Theo đơn"
            sections.append(f"<tr><td>{escape(service['name'])} ({escape(service['code'])})</td><td>{service['price']:,}</td><td>{unit}</td></tr>")
        sections.append("</tbody></table>")
    for day in sorted(tour["itinerary"], key=lambda row: row["day"]):
        sections.append(f"<h2>Ngày {day['day']}</h2><table><thead><tr><th>Thời gian</th><th>Địa điểm</th><th>Nội dung</th></tr></thead><tbody>")
        for activity in sorted(day["activities"], key=lambda row: time.fromisoformat(row["start"])):
            sections.append(f"<tr><td>{escape(activity['start'])}–{escape(activity['end'])}</td><td>{escape(activity['place'])}</td><td>{escape(activity['description'])}</td></tr>")
        sections.append("</tbody></table>")
    sections.append("</body></html>")
    return "\n".join(sections)


def write_program(program: dict, path, *, overwrite: bool = False) -> Path:
    """Ghi nguyên khối, chỉ thay tệp cũ khi caller đã xác nhận."""
    target = Path(path)
    if target.suffix.lower() not in {".html", ".htm"}:
        raise ValueError("Chọn tệp .html hoặc .htm để lưu chương trình Tour.")
    content = render_program(program)
    if not overwrite:
        # Chế độ x từ chối tên đích đã có, kể cả tệp xuất hiện sau hộp thoại.
        with target.open("x", encoding="utf-8") as stream:
            try:
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            except OSError:
                stream.close()
                target.unlink(missing_ok=True)
                raise
        return target
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=target.parent,
                                         prefix=target.name + ".", delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, target)
        return target
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
