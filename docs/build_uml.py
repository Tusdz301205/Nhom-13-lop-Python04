"""Generate class inventory and UML from production declarations and imports."""

import ast
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from report_content import inventory

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs"
rows = inventory(ROOT)
names = {r["name"] for r in rows}
lines = ["classDiagram"]
links = set()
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
# Dependencies supplied at construction in main.py are not visible as class-name references in methods.
links.update(
    {
        ("MainWindow", "..>", "Session"),
        ("MainWindow", "..>", "TourService"),
        ("ServiceBase", "..>", "Session"),
        ("ServiceBase", "..>", "JsonStore"),
    }
)
for source, kind, target in sorted(links):
    lines.append("    " + source + " " + kind + " " + target)
(OUT / "uml_he_thong.mmd").write_text("\n".join(lines) + "\n", encoding="utf8")
(OUT / "class_inventory.json").write_text(
    json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf8"
)
groups = [
    "GUI / Tkinter",
    "Service / Manager",
    "Repository / Storage",
    "Model / Domain",
    "Utilities / Authentication",
]
im = Image.new("RGB", (2300, 1900), "white")
d = ImageDraw.Draw(im)
font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 31)
small = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 26)
positions = [
    (60, 60, 2260, 380),
    (60, 500, 2260, 800),
    (60, 920, 1120, 1210),
    (1220, 920, 2260, 1580),
    (60, 1330, 1120, 1580),
]
for group, box in zip(groups, positions):
    members = [r["name"] for r in rows if r["group"] == group]
    d.rectangle(box, outline="#22344A", width=4)
    d.text((box[0] + 25, box[1] + 20), group + " (" + str(len(members)) + ")", font=font, fill="black")
    width = 105 if box[2] - box[0] > 1200 else 45
    import textwrap

    content = "\n".join(textwrap.wrap(" · ".join(members), width=width))
    d.multiline_text((box[0] + 25, box[1] + 85), content, font=small, fill="black", spacing=15)
for start, end in [
    ((1160, 380), (1160, 500)),
    ((600, 800), (600, 920)),
    ((1700, 800), (1700, 920)),
    ((600, 1330), (600, 1210)),
]:
    d.line((start, end), fill="#22344A", width=4)
    x, y = end
    sign = 1 if y > start[1] else -1
    d.polygon([(x, y), (x - 13, y - 22 * sign), (x + 13, y - 22 * sign)], fill="#22344A")
d.text(
    (70, 1700),
    "Sơ đồ tổng quan các tầng. UML Class đầy đủ ở uml_he_thong.mmd.",
    font=small,
    fill="black",
)
d.text(
    (70, 1760),
    "Mũi tên hướng về tầng được sử dụng. Sơ đồ trình bày các phụ thuộc chính.",
    font=small,
    fill="black",
)
im.save(OUT / "uml_tich_hop.png", dpi=(300, 300))
im = Image.new("RGB", (2200, 1600), "white")
d = ImageDraw.Draw(im)
font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 29)
small = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 26)
boxes = {
    "ServiceBase": (800, 50, 1400, 230, "+ store, session, now"),
    "DatTourService": (800, 420, 1400, 700, "+ book(), quote()\n+ amend_booking()\n+ resolve_cancel()"),
    "TourService": (80, 420, 650, 700, "Façade tương thích\nKế thừa các Service"),
    "DomainMapper": (800, 900, 1400, 1160, "+ booking(), total()\n+ service_line()"),
    "DatTour": (1600, 650, 2160, 970, "+ _gia_ve_hanh_khach\n+ tinh_tong_tien()\n+ chuyen_trang_thai()"),
    "DichVuDatTour": (1600, 1180, 2160, 1450, "+ so_luong, don_gia_da_chot\n+ tinh_thanh_tien()"),
}
for name, (x1, y1, x2, y2, body) in boxes.items():
    d.rectangle((x1, y1, x2, y2), outline="black", width=3)
    d.text((x1 + 20, y1 + 15), name, font=font, fill="black")
    d.line((x1, y1 + 60, x2, y1 + 60), fill="black", width=2)
    d.multiline_text((x1 + 20, y1 + 80), body, font=small, fill="black", spacing=16)


def relation(start, end, inherit=False):
    d.line((start, end), fill="black", width=3)
    import math

    dx = end[0] - start[0]
    dy = end[1] - start[1]
    length = math.hypot(dx, dy)
    ux = dx / length
    uy = dy / length
    tip = end
    left = (end[0] - ux * 28 - uy * 15, end[1] - uy * 28 + ux * 15)
    right = (end[0] - ux * 28 + uy * 15, end[1] - uy * 28 - ux * 15)
    if inherit:
        d.polygon((tip, left, right), fill="white", outline="black", width=3)
    else:
        d.line((left, tip, right), fill="black", width=3)


relation((1100, 420), (1100, 230), True)
relation((650, 560), (800, 560), True)
relation((1100, 700), (1100, 900))
relation((1400, 990), (1600, 850))
relation((1400, 1100), (1600, 1280))
relation((1880, 970), (1880, 1180))
d.text(
    (70, 1495),
    "Tam giác rỗng hướng về lớp cha. Mũi tên mở hướng đến lớp được sử dụng.",
    font=small,
    fill="black",
)
im.save(OUT / "uml_dang_ky.png", dpi=(300, 300))
print("Class count", len(rows))
