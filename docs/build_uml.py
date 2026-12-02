"""Build editable vector diagrams and matching high-resolution report figures."""

import ast
import html
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from report_content import inventory

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs"
INK = "#20364A"
LINE = "#536B7E"
BLUE = "#E8F1FA"
GREEN = "#E8F3EF"
LILAC = "#F0ECF8"
SAND = "#FBF2DF"
GRAY = "#F2F5F7"
SCALE = 2


class Figure:
    """Draw identical editable SVG and PNG geometry, with measured font sizes."""

    def __init__(self, name, height):
        self.name = name
        self.width, self.height = 1200, height
        self.image = Image.new("RGB", (1200 * SCALE, height * SCALE), "white")
        self.draw = ImageDraw.Draw(self.image)
        self.svg = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="{height}" viewBox="0 0 1200 {height}">',
            '<rect width="100%" height="100%" fill="white"/>',
        ]
        self.fonts = {}

    def text(self, x, y, value, size=28, bold=False, anchor="start", color=INK):
        font_path = "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf"
        key = size, bold
        if key not in self.fonts:
            self.fonts[key] = ImageFont.truetype(font_path, size * SCALE)
        font = self.fonts[key]
        for index, line in enumerate(value.split("\n")):
            top = y + index * size * 1.34
            width = self.draw.textlength(line, font=font) / SCALE
            left = x - (width / 2 if anchor == "middle" else width if anchor == "end" else 0)
            self.draw.text((left * SCALE, top * SCALE), line, font=font, fill=color)
            self.svg.append(
                f'<text x="{x}" y="{top + size * 0.94}" font-family="Arial, sans-serif" font-size="{size}" font-weight="{700 if bold else 400}" text-anchor="{anchor}" fill="{color}">{html.escape(line)}</text>'
            )

    def rect(self, x, y, w, h, fill=GRAY, rounded=False):
        xy = (x * SCALE, y * SCALE, (x + w) * SCALE, (y + h) * SCALE)
        if rounded:
            self.draw.rounded_rectangle(xy, radius=14 * SCALE, fill=fill, outline=LINE, width=2 * SCALE)
        else:
            self.draw.rectangle(xy, fill=fill, outline=LINE, width=2 * SCALE)
        self.svg.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{14 if rounded else 0}" fill="{fill}" stroke="{LINE}" stroke-width="2"/>'
        )

    def poly(self, points, fill="white"):
        self.draw.polygon([(x * SCALE, y * SCALE) for x, y in points], fill=fill)
        self.draw.line(
            [(x * SCALE, y * SCALE) for x, y in points + [points[0]]], fill=LINE, width=2 * SCALE
        )
        self.svg.append(
            '<polygon points="'
            + " ".join(f"{x},{y}" for x, y in points)
            + f'" fill="{fill}" stroke="{LINE}" stroke-width="2"/>'
        )

    def line(self, points, kind="arrow"):
        dashed = kind == "dependency"
        for a, b in zip(points, points[1:]):
            if dashed:
                length = math.dist(a, b)
                for start in range(0, math.ceil(length), 15):
                    end = min(start + 8, length)
                    p = (a[0] + (b[0] - a[0]) * start / length, a[1] + (b[1] - a[1]) * start / length)
                    q = (a[0] + (b[0] - a[0]) * end / length, a[1] + (b[1] - a[1]) * end / length)
                    self.draw.line(
                        [(p[0] * SCALE, p[1] * SCALE), (q[0] * SCALE, q[1] * SCALE)],
                        fill=LINE,
                        width=2 * SCALE,
                    )
            else:
                self.draw.line(
                    [(a[0] * SCALE, a[1] * SCALE), (b[0] * SCALE, b[1] * SCALE)],
                    fill=LINE,
                    width=2 * SCALE,
                )
        self.svg.append(
            '<polyline points="'
            + " ".join(f"{x},{y}" for x, y in points)
            + f'" fill="none" stroke="{LINE}" stroke-width="2"'
            + (' stroke-dasharray="8 7"' if dashed else "")
            + "/>"
        )
        if kind in ("association", "plain"):
            return
        a, b = points[-2:]
        length = math.dist(a, b)
        ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
        left = (b[0] - ux * 19 - uy * 10, b[1] - uy * 19 + ux * 10)
        right = (b[0] - ux * 19 + uy * 10, b[1] - uy * 19 - ux * 10)
        if kind == "inheritance":
            self.poly([b, left, right])
        else:
            self.line([left, b, right], "plain")

    def diamond(self, x, y):
        self.poly([(x, y), (x + 12, y + 20), (x, y + 40), (x - 12, y + 20)], INK)

    def title(self, title, subtitle):
        self.text(40, 20, title, 34, True)
        self.text(40, 75, subtitle, 25)

    def box(self, x, y, w, h, title, body, fill=GRAY):
        self.rect(x, y, w, h, fill, True)
        self.text(x + 24, y + 17, title, 31, True)
        self.text(x + 24, y + 66, body, 27)

    def cls(self, x, y, name, attrs, methods, width=490):
        height = 180 if len(attrs) <= 1 else 210
        self.rect(x, y, width, height, "white")
        self.rect(x, y, width, 50, BLUE)
        self.text(x + width / 2, y + 8, name, 29, True, "middle")
        self.text(x + 18, y + 61, "\n".join(attrs), 25)
        split = y + 68 + max(1, len(attrs)) * 34
        self.line([(x, split), (x + width, split)], "plain")
        self.text(x + 18, split + 10, "\n".join(methods), 25)
        return height

    def save(self):
        self.svg.append("</svg>")
        (OUT / (self.name + ".svg")).write_text("\n".join(self.svg), encoding="utf8")
        self.image.save(OUT / (self.name + ".png"), dpi=(300, 300))


def build_architecture():
    f = Figure("uml_tich_hop", 1120)
    f.title("Kiến trúc tổng thể hệ thống", "Các mũi tên thể hiện chiều gọi hoặc sử dụng dữ liệu")
    f.box(50, 145, 810, 145, "GUI / Tkinter", "Màn hình, biểu mẫu và tương tác người dùng", BLUE)
    f.box(
        50,
        365,
        810,
        150,
        "Service / Manager",
        "Điều phối nghiệp vụ, kiểm tra quyền và trạng thái",
        GREEN,
    )
    f.box(50, 595, 370, 210, "Model / Domain", "Xác thực đối tượng\nTính giá và sức chứa", LILAC)
    f.box(490, 595, 370, 210, "Repository", "Ánh xạ đối tượng\nTruy xuất tài khoản", SAND)
    f.box(
        50,
        885,
        810,
        170,
        "JSON Storage",
        "Giao dịch, sao lưu và khôi phục\ntours.json · accounts.json",
        SAND,
    )
    f.box(920, 365, 230, 290, "Xác thực", "Session\nBăm mật khẩu\nĐăng nhập\nPhân quyền", GRAY)
    f.line([(455, 290), (455, 365)])
    f.line([(235, 515), (235, 595)])
    f.line([(675, 515), (675, 595)])
    f.line([(490, 700), (420, 700)])
    f.line([(675, 805), (675, 885)])
    f.line([(90, 515), (20, 515), (20, 970), (50, 970)])
    f.line([(860, 220), (1035, 220), (1035, 365)], "dependency")
    f.line([(860, 440), (920, 440)], "dependency")
    f.text(110, 1072, "Repository và JSON Storage cùng thuộc nhóm lưu trữ của thiết kế năm tầng.", 24)
    f.save()


def build_domain():
    f = Figure("uml_dang_ky", 1300)
    f.title("Các lớp nghiệp vụ chính", "Liên kết theo mã và các danh sách do đối tượng quản lý")
    f.cls(50, 145, "Tour", ["+ ma_tour, ten_tour", "+ ma_diem_den, trang_thai"], ["+ dang_kinh_doanh()"])
    f.cls(
        670,
        145,
        "LichTrinh",
        ["+ ma_lich_trinh, ma_tour", "- _danh_sach_hoat_dong"],
        ["+ them_hoat_dong()"],
    )
    f.cls(
        50,
        440,
        "DotKhoiHanh",
        ["+ ma_dot_khoi_hanh, ma_tour", "+ suc_chua, trang_thai"],
        ["+ co_du_cho()"],
    )
    f.cls(
        670,
        440,
        "HoatDongLichTrinh",
        ["+ ma_lich_trinh, ngay_thu", "+ gio_bat_dau, gio_ket_thuc"],
        ["+ kiem_tra_thoi_gian_hop_le()"],
    )
    f.cls(
        50,
        735,
        "DatTour",
        ["+ ma_dat_tour, ma_dot_khoi_hanh", "- _danh_sach_dich_vu"],
        ["+ tinh_tong_tien()"],
    )
    f.cls(670, 735, "HanhKhach", ["+ ma_dat_tour, ho_ten"], ["+ kiem_tra_hop_le()"])
    f.cls(50, 1030, "DichVuDatTour", ["+ ma_dat_tour, ma_dich_vu"], ["+ tinh_thanh_tien()"])
    f.cls(670, 1030, "DichVu", ["+ ma_dich_vu, ten_dich_vu"], ["+ dang_cung_cap()"])
    # Associations are stored through identifiers, rather than object containment.
    f.line([(540, 250), (670, 250)], "association")
    f.text(552, 212, "1", 25)
    f.text(632, 212, "1", 25)
    f.line([(295, 355), (295, 440)], "association")
    f.text(313, 359, "1", 25)
    f.text(313, 402, "0..*", 25)
    f.line([(915, 395), (915, 440)], "association")
    f.diamond(915, 355)
    f.text(940, 360, "1", 25)
    f.text(940, 407, "0..*", 25)
    f.line([(295, 650), (295, 735)], "association")
    f.text(313, 654, "1", 25)
    f.text(313, 698, "0..*", 25)
    f.line([(540, 840), (670, 840)], "association")
    f.text(552, 802, "1", 25)
    f.text(610, 802, "1..*", 25)
    f.line([(295, 985), (295, 1030)], "association")
    f.diamond(295, 945)
    f.text(319, 950, "1", 25)
    f.text(319, 997, "0..*", 25)
    f.line([(540, 1110), (670, 1110)], "association")
    f.text(548, 1072, "0..*", 25)
    f.text(632, 1072, "1", 25)
    f.text(50, 1230, "Nét liền là kết hợp theo mã. Hình thoi đặc đặt ở lớp sở hữu thành phần.", 25)
    f.text(50, 1264, "Tour có một lịch trình chuẩn. Tour nháp có thể chưa khai báo hoạt động.", 24)
    f.save()


def build_services():
    f = Figure("uml_xu_ly", 1320)
    f.title("Phối hợp xử lý và lưu trữ", "Một số lớp tiêu biểu trong luồng đăng ký và xác thực")
    f.cls(50, 145, "ServiceBase", ["+ store, session, now"], ["- _change()", "- _occupied()"])
    f.cls(680, 145, "JsonStore", ["+ path, collections"], ["+ read(), update()", "+ restore_backup()"])
    f.cls(50, 465, "DatTourService", [], ["+ book(), quote()", "+ amend_booking(), resolve_cancel()"])
    f.cls(680, 465, "AccountRepository", [], ["+ get(), all_users()", "+ add(), replace_password()"])
    f.cls(50, 785, "TourService", [], ["+ book(), quote() {inherited}"])
    f.cls(680, 785, "Session", ["+ username, role"], ["+ login(), require()", "+ change_password()"])
    f.cls(
        50,
        1050,
        "DomainMapper",
        [],
        ["+ departure(), passenger(), booking() {static}", "+ service_line(), total() {static}"],
        width=1110,
    )
    f.line([(295, 465), (295, 325)], "inheritance")
    f.line([(925, 465), (925, 325)], "inheritance")
    f.line([(295, 785), (295, 645)], "inheritance")
    f.line([(925, 785), (925, 645)], "dependency")
    f.line([(540, 220), (680, 220)], "dependency")
    f.text(557, 178, "sử dụng", 24)
    f.line([(540, 280), (610, 280), (610, 870), (680, 870)], "dependency")
    f.line([(75, 645), (20, 645), (20, 1120), (50, 1120)], "dependency")
    f.text(50, 1280, "Tam giác rỗng hướng về lớp cha. Nét đứt hướng về lớp được sử dụng.", 24)
    f.save()


def build_flow():
    f = Figure("luong_dang_ky", 1490)
    f.title("Quy trình đăng ký Tour", "Báo giá trước và kiểm tra lại khi xác nhận đơn")

    def action(y, text, fill=BLUE):
        f.rect(400, y, 740, 85, fill, True)
        f.text(770, y + 21, text, 29, False, "middle")

    def decision(y, text):
        f.poly([(770, y), (1140, y + 75), (770, y + 150), (400, y + 75)], GREEN)
        f.text(770, y + 36, text, 27, False, "middle")

    action(130, "Tìm và chọn đợt khởi hành")
    action(255, "Nhập liên hệ, hành khách và dịch vụ")
    decision(380, "Có quyền, còn chỗ,\nTour và đợt cho phép đăng ký?")
    action(580, "Tính tuổi, giá vé và dịch vụ")
    action(705, "Xem bảng tính và xác nhận")
    decision(830, "Kiểm tra lại điều kiện\nvà báo giá dưới khóa ghi")
    action(1035, "Chốt chính sách và tạo bản ghi đơn", GREEN)
    action(1160, "Sao lưu và ghi JSON an toàn", SAND)
    action(1340, "Hiển thị đơn đã xác nhận", GREEN)
    for a, b in [
        (215, 255),
        (340, 380),
        (530, 580),
        (665, 705),
        (790, 830),
        (980, 1035),
        (1120, 1160),
        (1245, 1340),
    ]:
        f.line([(770, a), (770, b)])
    f.text(790, 538, "Hợp lệ", 24)
    f.text(790, 987, "Hợp lệ", 24)
    f.box(35, 385, 300, 190, "Thông báo lỗi", "Quyền, trạng thái\nhoặc chỗ trống\nchưa đáp ứng", GRAY)
    f.line([(400, 455), (335, 455)])
    f.text(342, 415, "Sai", 24)
    f.box(
        35,
        830,
        300,
        220,
        "Yêu cầu sửa",
        "Đợt đã thay đổi\nhoặc báo giá đổi\nXem lại trước\nkhi xác nhận",
        GRAY,
    )
    f.line([(400, 905), (335, 905)])
    f.text(342, 865, "Sai", 24)
    f.text(40, 1120, "Nếu ghi file lỗi,", 25)
    f.text(40, 1155, "hệ thống báo lỗi", 25)
    f.text(40, 1190, "và giữ dữ liệu cũ.", 25)
    f.line([(400, 1202), (330, 1202)], "dependency")
    f.text(435, 1450, "Quá trình ghi thành công mới công nhận đơn được lưu.", 24)
    f.save()


def full_inventory():
    rows = inventory(ROOT)
    names = {r["name"] for r in rows}
    lines, links = ["classDiagram"], set()
    for row in rows:
        lines.append("    class " + row["name"] + " {")
        for method in row["methods"][:7]:
            lines.append("        +" + method + "()")
        lines.append("    }")
        for base in row["bases"]:
            if base in names:
                links.add((base, "<|--", row["name"]))
        tree = ast.parse((ROOT / row["file"]).read_text(encoding="utf-8-sig"))
        declaration = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == row["name"])
        for node in ast.walk(declaration):
            if (
                isinstance(node, ast.Name)
                and node.id in names
                and node.id != row["name"]
                and node.id not in row["bases"]
            ):
                links.add((row["name"], "..>", node.id))
    links.update(
        {
            ("MainWindow", "..>", "Session"),
            ("MainWindow", "..>", "TourService"),
            ("ServiceBase", "..>", "Session"),
            ("ServiceBase", "..>", "JsonStore"),
        }
    )
    lines.extend("    " + a + " " + kind + " " + b for a, kind, b in sorted(links))
    (OUT / "uml_he_thong.mmd").write_text("\n".join(lines) + "\n", encoding="utf8")
    (OUT / "class_inventory.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf8"
    )
    print("Class count", len(rows))


if __name__ == "__main__":
    full_inventory()
    build_architecture()
    build_domain()
    build_services()
    build_flow()
    print("Four SVG and PNG diagrams generated.")
