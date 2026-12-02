"""Rebuild the progress report from checked source and evidence files."""

import re
from pathlib import Path
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs"


def field(paragraph, instruction, text=""):
    sequence = re.match(r"SEQ (Bang|Hinh)\b", instruction)
    if sequence:
        prefix = "ref" + sequence.group(1)
        bookmarks = paragraph.part.element.xpath(".//w:bookmarkStart")
        serial = 1 + sum(b.get(qn("w:name"), "").startswith(prefix) for b in bookmarks)
        bookmark_id = str(1 + max((int(b.get(qn("w:id"))) for b in bookmarks), default=0))
        start = OxmlElement("w:bookmarkStart")
        start.set(qn("w:id"), bookmark_id)
        start.set(qn("w:name"), prefix + str(serial))
        paragraph._p.append(start)
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    code = OxmlElement("w:instrText")
    code.set(qn("xml:space"), "preserve")
    code.text = instruction
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for element in (begin, code, separate):
        paragraph.add_run()._r.append(element)
    paragraph.add_run(text)
    paragraph.add_run()._r.append(end)
    if sequence:
        close = OxmlElement("w:bookmarkEnd")
        close.set(qn("w:id"), bookmark_id)
        paragraph._p.append(close)


def build():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.top_margin = sec.bottom_margin = Cm(2)
    sec.left_margin, sec.right_margin = Cm(3), Cm(2)
    sec.different_first_page_header_footer = True
    for name, size in [
        ("Normal", 13),
        ("Title", 18),
        ("Heading 1", 14),
        ("Heading 2", 13),
        ("Heading 3", 13),
        ("Caption", 11),
    ]:
        style = doc.styles[name]
        style.font.name = "Times New Roman"
        lang = OxmlElement("w:lang")
        lang.set(qn("w:val"), "vi-VN")
        style.element.get_or_add_rPr().append(lang)
        style.font.size = Pt(size)
        style.font.color.rgb = RGBColor(0, 0, 0)
        rf = style.element.get_or_add_rPr().find(qn("w:rFonts"))
        if rf is not None:
            for attr in list(rf.attrib):
                if "Theme" in attr:
                    del rf.attrib[attr]
            for face in ("ascii", "hAnsi", "eastAsia", "cs"):
                rf.set(qn("w:" + face), "Times New Roman")
        pp = style.element.find(qn("w:pPr"))
        if pp is not None:
            for border in list(pp.findall(qn("w:pBdr"))):
                pp.remove(border)
        style.paragraph_format.space_after = Pt(6)
        style.paragraph_format.line_spacing = 1.5 if name == "Normal" else 1.12
        style.paragraph_format.widow_control = True
        style.paragraph_format.first_line_indent = Cm(1 if name == "Normal" else 0)
        if name.startswith("Heading"):
            style.font.bold = True
            style.paragraph_format.keep_with_next = True
            style.paragraph_format.space_before = Pt(9)
    for label in ("TOC 1", "TOC 2", "Table of Figures"):
        if label not in doc.styles:
            doc.styles.add_style(label, WD_STYLE_TYPE.PARAGRAPH)
        nav = doc.styles[label]
        nav.base_style = doc.styles["Normal"]
        nav.font.name = "Times New Roman"
        nav.font.size = Pt(12)
        nav.paragraph_format.line_spacing = 1.08
        nav.paragraph_format.space_after = Pt(3)
        nav.paragraph_format.space_before = Pt(2 if label == "TOC 1" else 0)
        nav.paragraph_format.first_line_indent = Cm(0)
        nav.paragraph_format.left_indent = Cm(0.5 if label == "TOC 2" else 0)
        nav.font.bold = label == "TOC 1"
    doc.styles["Title"].font.bold = True
    # Heading numbering is linked to Word paragraph styles.
    nums = doc.part.numbering_part.element
    abstract = OxmlElement("w:abstractNum")
    abstract.set(qn("w:abstractNumId"), "77")
    for level, style, fmt in [(0, "Heading1", "PHẦN %1. "), (1, "Heading2", "%1.%2. ")]:
        lv = OxmlElement("w:lvl")
        lv.set(qn("w:ilvl"), str(level))
        for tag, val in [("start", "1"), ("numFmt", "decimal"), ("pStyle", style), ("lvlText", fmt)]:
            el = OxmlElement("w:" + tag)
            el.set(qn("w:val"), val)
            lv.append(el)
        abstract.append(lv)
    nums.append(abstract)
    num = OxmlElement("w:num")
    num.set(qn("w:numId"), "77")
    aid = OxmlElement("w:abstractNumId")
    aid.set(qn("w:val"), "77")
    num.append(aid)
    nums.append(num)
    for i in (1, 2):
        pp = doc.styles[f"Heading {i}"].element.get_or_add_pPr()
        np = OxmlElement("w:numPr")
        il = OxmlElement("w:ilvl")
        il.set(qn("w:val"), str(i - 1))
        np.append(il)
        ni = OxmlElement("w:numId")
        ni.set(qn("w:val"), "77")
        np.append(ni)
        pp.append(np)
    h = sec.header.paragraphs[0]
    h.text = "Nhóm 13 | Python04 | Báo cáo tiến độ"
    h.style = "Header"
    h.runs[0].font.name = "Times New Roman"
    h.runs[0].font.size = Pt(10)
    h.paragraph_format.first_line_indent = Cm(0)
    border = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    for key, value in {"val": "single", "sz": "4", "space": "3", "color": "CAD6D5"}.items():
        bottom.set(qn("w:" + key), value)
    border.append(bottom)
    h._p.get_or_add_pPr().append(border)
    foot = sec.footer.paragraphs[0]
    foot.alignment = WD_ALIGN_PARAGRAPH.CENTER
    field(foot, "PAGE")
    for r in foot.runs:
        r.font.size = Pt(11)

    def p(text):
        para = doc.add_paragraph()
        for part in re.split(r"(\{ref(?:Bang|Hinh)\d+\})", text):
            if part.startswith("{ref") and part.endswith("}"):
                field(para, "REF " + part[1:-1] + r" \h")
            else:
                para.add_run(part)
        para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        return para

    def heading(text, level=2):
        return doc.add_heading(text, level)

    def table(title, headers, rows):
        cap = doc.add_paragraph(style="Caption")
        cap.paragraph_format.keep_with_next = True
        cap.add_run("Bảng ")
        field(cap, "SEQ Bang \\* ARABIC")
        cap.add_run(" " + title)
        t = doc.add_table(rows=1, cols=len(headers))
        t.autofit = False
        widths = {
            6: (1.5, 2.45, 3.25, 3.65, 3.65, 1.5),
            3: ((5.9, 1.8, 8.3) if headers[0] == "Nhóm" else (3.45, 5.25, 7.3)),
            2: (5.0, 11.0),
            4: (3.3, 3.4, 4.2, 5.1),
            5: (2.2, 3.0, 3.5, 3.8, 3.5),
        }[len(headers)]
        for col, width in zip(t.columns, widths):
            col.width = Cm(width)
        for c, txt in zip(t.rows[0].cells, headers):
            c.text = txt
        repeat = OxmlElement("w:tblHeader")
        t.rows[0]._tr.get_or_add_trPr().append(repeat)
        for row in rows:
            for c, txt in zip(t.add_row().cells, row):
                c.text = str(txt)
        for ri, row in enumerate(t.rows):
            trpr = row._tr.get_or_add_trPr()
            trpr.append(OxmlElement("w:cantSplit"))
            for c, width in zip(row.cells, widths):
                c.width = Cm(width)
                tc = c._tc.get_or_add_tcPr()
                borders = OxmlElement("w:tcBorders")
                for side in ("top", "left", "bottom", "right"):
                    e = OxmlElement("w:" + side)
                    e.set(qn("w:val"), "single")
                    e.set(qn("w:sz"), "4")
                    e.set(qn("w:color"), "D9D9D9")
                    borders.append(e)
                tc.append(borders)
                if ri == 0:
                    shade = OxmlElement("w:shd")
                    shade.set(qn("w:fill"), "E8EDF2")
                    tc.append(shade)
                for para in c.paragraphs:
                    para.paragraph_format.first_line_indent = Cm(0)
                    para.paragraph_format.line_spacing = 1.05
                    para.paragraph_format.space_after = Pt(2)
                    if ri == 0 or (
                        len(headers) == 6 and para.text.startswith("TC") and para.text[2:].isdigit()
                    ):
                        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    elif headers[0] == "Nhóm" and para.text.isnumeric():
                        para.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                    for r in para.runs:
                        r.font.size = Pt(11)
                        r.bold = ri == 0
        return t

    def section(text):
        para = heading(text, 1)
        para.paragraph_format.page_break_before = text == "PHÂN TÍCH YÊU CẦU"

    title = doc.add_paragraph("BÁO CÁO TIẾN ĐỘ ĐỒ ÁN PYTHON", style="Title")
    title.alignment = 1
    title.paragraph_format.space_before = Pt(105)
    title.paragraph_format.space_after = Pt(22)
    for text in [
        "ĐỀ TÀI 19",
        "HỆ THỐNG QUẢN LÝ TOUR VÀ LỊCH TRÌNH DU LỊCH",
        "Nhóm 13 – Lớp Python04",
        "Hồ Ngọc Tú",
        "Trang Trung Tiến",
        "Phạm Bảo Ngọc",
        "Ngày ghi nhận tiến độ 02/12/2026",
    ]:
        par = doc.add_paragraph(text)
        par.alignment = 1
        par.paragraph_format.first_line_indent = Cm(0)
        if text.startswith("HỆ THỐNG"):
            par.runs[0].bold = True
            par.runs[0].font.size = Pt(16)
            par.paragraph_format.space_after = Pt(28)
        if text.startswith("Ngày ghi nhận"):
            par.paragraph_format.space_before = Pt(28)
    doc.add_page_break()
    par = doc.add_paragraph("MỤC LỤC", style="Title")
    field(doc.add_paragraph(), 'TOC \\o "1-2" \\h \\z \\u')
    doc.add_page_break()
    doc.add_paragraph("DANH MỤC BẢNG VÀ HÌNH", style="Title")
    field(doc.add_paragraph(), 'TOC \\h \\z \\c "Bang"')
    field(doc.add_paragraph(), 'TOC \\h \\z \\c "Hinh"')
    from report_content import populate

    populate(doc, p, heading, table, section, field, ROOT, OUT)
    doc.core_properties.author = "Nhóm 13"
    doc.core_properties.title = "Báo cáo tiến độ hệ thống quản lý Tour và lịch trình du lịch"
    settings = doc.settings.element
    update = OxmlElement("w:updateFields")
    update.set(qn("w:val"), "true")
    settings.append(update)
    doc.save(OUT / "Bao_cao_tien_do_Nhom13.docx")
    print("Created", OUT / "Bao_cao_tien_do_Nhom13.docx")


if __name__ == "__main__":
    build()
