"""Renders the Project 6 report in APA 7 student-paper layout as module_summary.docx and module_summary.pdf.

Usage (from the project folder): .venv/bin/python report/apa_report.py .
The text lives in report_content.py; this file only handles layout.
"""
import re
import sys
from pathlib import Path

project = Path(sys.argv[1])
FIG_DIR = project / "figures"

TITLE = "RefCheck: Design and Evaluation of a Tool-Using Agent That Verifies Academic References"
TITLE_PAGE = ["Jesus Casal", "AI Mastery Capstone", "Project 6: Agentic AI Systems", "December 19, 2026"]
MINOR = {"a", "an", "the", "and", "or", "of", "to", "by", "for", "in", "on", "vs."}

# ---------------------------------------------------------------- content model
blocks = []  # (kind, payload)


def title_case(text: str) -> str:
    words = text.rstrip(".").split()
    return " ".join(w if (i and w.lower() in MINOR) else w[:1].upper() + w[1:] for i, w in enumerate(words))


def P(text: str, style: str = "body") -> None:
    if style == "h2":
        blocks.append(("h2", title_case(text)))
        return
    run_in = re.match(r"<b>([^<]+?)\.</b>\s+(.*)", text, re.S) if style == "body" else None
    if run_in:  # "<b>Heading.</b> text" becomes a Level 2 heading followed by a paragraph
        blocks.append(("h2", title_case(run_in.group(1))))
        blocks.append(("body", run_in.group(2)))
    else:
        blocks.append((style, text))


def figure(path: str, number: int, text: str, width: float = 5.6, note: str = "") -> None:
    blocks.append(("figure", dict(path=FIG_DIR / path, number=number, title=text, width=width, note=note)))


def table(number: int, title: str, rows: list, note: str, widths: list) -> None:
    blocks.append(("table", dict(number=number, title=title, rows=rows, note=note, widths=widths)))


def page_break() -> None:
    blocks.append(("pagebreak", None))


exec(Path(__file__).with_name("report_content.py").read_text())

NOTE_FIG = "Produced in agentic_system.ipynb."


def runs(markup: str):
    """Split simple inline markup into (text, bold, italic, mono, sub) runs."""
    markup = re.sub(r"<font face='Courier'>(.*?)</font>", r"<code>\1</code>", markup)
    out, state = [], {"b": False, "i": False, "code": False, "sub": False}
    for part in re.split(r"(</?(?:b|i|code|sub)>)", markup):
        tag = re.fullmatch(r"<(/?)(b|i|code|sub)>", part)
        if tag:
            state[tag.group(2)] = not tag.group(1)
        elif part:
            text = part.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
            out.append((text, state["b"], state["i"], state["code"], state["sub"]))
    return out


# ---------------------------------------------------------------- Word (.docx)
def build_docx(path: Path) -> None:
    from docx import Document
    from docx.enum.section import WD_SECTION
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Inches, Pt, RGBColor

    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.5), Inches(11)
    for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(sec, side, Inches(1))

    def set_font(style, size=12, bold=None):
        style.font.name = "Times New Roman"
        style.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
        style.font.size = Pt(size)
        style.font.color.rgb = RGBColor(0, 0, 0)
        if bold is not None:
            style.font.bold = bold
        pf = style.paragraph_format
        pf.line_spacing, pf.space_before, pf.space_after = 2.0, Pt(0), Pt(0)

    normal = doc.styles["Normal"]
    set_font(normal)
    for name, align in (("Heading 1", WD_ALIGN_PARAGRAPH.CENTER), ("Heading 2", WD_ALIGN_PARAGRAPH.LEFT)):
        st = doc.styles[name]
        set_font(st, bold=True)
        st.font.italic = False
        st.paragraph_format.alignment = align
        st.paragraph_format.keep_with_next = True
        st.paragraph_format.first_line_indent = Inches(0)

    # Page number, top right, on every page.
    hp = sec.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    hr = hp.add_run()
    for kind, text in (("begin", None), (None, "PAGE"), ("end", None)):
        if kind:
            el = OxmlElement("w:fldChar"); el.set(qn("w:fldCharType"), kind)
        else:
            el = OxmlElement("w:instrText"); el.set(qn("xml:space"), "preserve"); el.text = text
        hr._r.append(el)
    hr.font.name, hr.font.size = "Times New Roman", Pt(12)

    def para(markup="", align=None, indent=True, hanging=False, style=None, keep=False):
        p = doc.add_paragraph(style=style)
        pf = p.paragraph_format
        pf.line_spacing, pf.space_before, pf.space_after = 2.0, Pt(0), Pt(0)
        if align is not None:
            p.alignment = align
        if hanging:
            pf.left_indent, pf.first_line_indent = Inches(0.5), Inches(-0.5)
        elif indent:
            pf.first_line_indent = Inches(0.5)
        if keep:
            pf.keep_with_next = True
        for text, b, i, code, sub in runs(markup):
            r = p.add_run(text)
            r.bold, r.italic = b or None, i or None
            if code:
                r.font.name = "Courier New"; r.font.size = Pt(11)
            if sub:
                r.font.subscript = True
        return p

    # Title page: title in the upper half, then author lines.
    for _ in range(3):
        para("", indent=False)
    para(f"<b>{TITLE}</b>", WD_ALIGN_PARAGRAPH.CENTER, indent=False)
    para("", indent=False)
    for line in TITLE_PAGE:
        para(line, WD_ALIGN_PARAGRAPH.CENTER, indent=False)
    doc.paragraphs[-1].add_run().add_break(WD_BREAK.PAGE)
    para(f"<b>{TITLE}</b>", WD_ALIGN_PARAGRAPH.CENTER, indent=False)

    for kind, data in blocks:
        if kind == "h1":
            doc.add_paragraph(data, style="Heading 1").paragraph_format.line_spacing = 2.0
        elif kind == "h2":
            doc.add_paragraph(data, style="Heading 2").paragraph_format.line_spacing = 2.0
        elif kind == "body":
            para(data)
        elif kind == "ref":
            para(data, indent=False, hanging=True)
        elif kind == "pagebreak":
            doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
        elif kind == "figure":
            para(f"<b>Figure {data['number']}</b>", indent=False, keep=True)
            para(f"<i>{data['title']}</i>", indent=False, keep=True)
            pic = doc.add_paragraph(); pic.paragraph_format.keep_with_next = True
            pic.paragraph_format.line_spacing = 1.0
            pic.add_run().add_picture(str(data["path"]), width=Inches(data["width"]))
            para(f"<i>Note.</i> {data['note'] or NOTE_FIG}", indent=False)
        elif kind == "table":
            para(f"<b>Table {data['number']}</b>", indent=False, keep=True)
            para(f"<i>{data['title']}</i>", indent=False, keep=True)
            rows = data["rows"]
            t = doc.add_table(rows=len(rows), cols=len(rows[0]))
            t.alignment = WD_TABLE_ALIGNMENT.CENTER
            widths = data["widths"]
            for ri, row in enumerate(rows):
                for ci, val in enumerate(row):
                    cell = t.cell(ri, ci)
                    cell.width = Inches(widths[ci])
                    cp = cell.paragraphs[0]
                    cp.paragraph_format.line_spacing = 1.0
                    cp.paragraph_format.first_line_indent = Inches(0)
                    cp.alignment = WD_ALIGN_PARAGRAPH.LEFT if ci == 0 else WD_ALIGN_PARAGRAPH.RIGHT
                    r = cp.add_run(val); r.font.size = Pt(11)
                    if ri == 0:
                        r.bold = True
                    # APA tables: horizontal rules only (top, under the header, bottom).
                    borders = OxmlElement("w:tcBorders")
                    for edge, on in (("top", ri == 0), ("bottom", ri in (0, len(rows) - 1))):
                        el = OxmlElement(f"w:{edge}")
                        el.set(qn("w:val"), "single" if on else "nil")
                        el.set(qn("w:sz"), "6"); el.set(qn("w:color"), "000000")
                        borders.append(el)
                    for edge in ("left", "right"):
                        el = OxmlElement(f"w:{edge}"); el.set(qn("w:val"), "nil"); borders.append(el)
                    cell._tc.get_or_add_tcPr().append(borders)
            para(f"<i>Note.</i> {data['note']}", indent=False)

    doc.core_properties.title = TITLE
    doc.core_properties.author = TITLE_PAGE[0]
    doc.save(path)


# ---------------------------------------------------------------- PDF
def build_pdf(path: Path) -> None:
    from reportlab.lib.enums import TA_CENTER, TA_LEFT
    from reportlab.lib.fonts import addMapping
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import (CondPageBreak, Image, KeepTogether, PageBreak, Paragraph,
                                    SimpleDocTemplate, Spacer, Table, TableStyle)

    base = "/System/Library/Fonts/Supplemental/Times New Roman"
    for name, suffix in (("TNR", ""), ("TNR-B", " Bold"), ("TNR-I", " Italic"), ("TNR-BI", " Bold Italic")):
        pdfmetrics.registerFont(TTFont(name, f"{base}{suffix}.ttf"))
    for b, i, name in ((0, 0, "TNR"), (1, 0, "TNR-B"), (0, 1, "TNR-I"), (1, 1, "TNR-BI")):
        addMapping("TNR", b, i, name)

    DS = 24  # double spacing for 12 pt type
    body = ParagraphStyle("body", fontName="TNR", fontSize=12, leading=DS, firstLineIndent=0.5 * inch, alignment=TA_LEFT)
    plain = ParagraphStyle("plain", parent=body, firstLineIndent=0)
    center = ParagraphStyle("center", parent=plain, alignment=TA_CENTER)
    h1 = ParagraphStyle("h1", parent=center, fontName="TNR-B")
    h2 = ParagraphStyle("h2", parent=plain, fontName="TNR-B")
    ref = ParagraphStyle("ref", parent=plain, leftIndent=0.5 * inch, firstLineIndent=-0.5 * inch)

    def mk(markup, style):
        markup = markup.replace("<code>", "<font face='Courier' size='11'>").replace("</code>", "</font>")
        return Paragraph(markup, style)

    story = [Spacer(1, 3 * DS), mk(f"<b>{TITLE}</b>", center), Spacer(1, DS)]
    story += [mk(line, center) for line in TITLE_PAGE]
    story += [PageBreak(), mk(f"<b>{TITLE}</b>", center)]

    for kind, data in blocks:
        if kind in ("h1", "h2"):
            story += [CondPageBreak(1.4 * inch), mk(data, h1 if kind == "h1" else h2)]
        elif kind == "body":
            story.append(mk(data, body))
        elif kind == "ref":
            story.append(mk(data, ref))
        elif kind == "pagebreak":
            story.append(PageBreak())
        elif kind == "figure":
            img = Image(str(data["path"]))
            ratio = img.imageHeight / img.imageWidth
            img.drawWidth, img.drawHeight = data["width"] * inch, data["width"] * inch * ratio
            story.append(KeepTogether([mk(f"<b>Figure {data['number']}</b>", plain),
                                       mk(f"<i>{data['title']}</i>", plain), img,
                                       mk(f"<i>Note.</i> {data['note'] or NOTE_FIG}", plain)]))
        elif kind == "table":
            tbl = Table(data["rows"], colWidths=[w * inch for w in data["widths"]])
            tbl.setStyle(TableStyle([
                ("FONT", (0, 0), (-1, -1), "TNR", 11), ("FONT", (0, 0), (-1, 0), "TNR-B", 11),
                ("LINEABOVE", (0, 0), (-1, 0), 0.8, "black"), ("LINEBELOW", (0, 0), (-1, 0), 0.5, "black"),
                ("LINEBELOW", (0, -1), (-1, -1), 0.8, "black"), ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]))
            story.append(KeepTogether([mk(f"<b>Table {data['number']}</b>", plain),
                                       mk(f"<i>{data['title']}</i>", plain), tbl,
                                       mk(f"<i>Note.</i> {data['note']}", plain)]))

    def page_number(canvas, doc):
        canvas.setFont("TNR", 12)
        canvas.drawRightString(letter[0] - inch, letter[1] - 0.5 * inch - 6, str(doc.page))

    SimpleDocTemplate(str(path), pagesize=letter, leftMargin=inch, rightMargin=inch, topMargin=inch,
                      bottomMargin=inch, title=TITLE, author=TITLE_PAGE[0]).build(
        story, onFirstPage=page_number, onLaterPages=page_number)


build_docx(project / "module_summary.docx")
build_pdf(project / "module_summary.pdf")
print("wrote module_summary.docx and module_summary.pdf;", sum(k == "h2" for k, _ in blocks), "level-2 headings")
