"""Renders the Project 6 report inside the course APA 7 template (module_summary.docx), then exports module_summary.pdf with Pages.

Usage (from the project folder): .venv/bin/python report/apa_report.py .
The text lives in report_content.py; this file only handles layout.
"""
import re
import sys
from pathlib import Path

project = Path(sys.argv[1])
FIG_DIR = project / "figures"

TITLE = "RefCheck: Design and Evaluation of a Tool-Using Agent That Verifies Academic References"
TITLE_PAGE = ["Jesus Casal", "AI Mastery Capstone", "Project 6: Agentic AI Systems", "December 23, 2026"]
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


# ---------------------------------------------------------------- Word (.docx), built inside the course APA template
TEMPLATE = Path(__file__).with_name("apa-7-template.docx")


def build_docx(path: Path) -> None:
    """Fill the course's APA 7 template with the report.

    The template's page setup, fonts, header and page-number field are kept unchanged.
    Only its example paragraphs are replaced, using the same paragraph formatting the
    template uses (double spacing, 0.5 in first-line indent, bold centred headings,
    title 2.5 in from the top, hanging-indent references).
    """
    from docx import Document
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Inches, Pt, Twips

    doc = Document(TEMPLATE)
    body = doc.element.body
    for el in list(body):
        if el.tag != qn("w:sectPr"):
            body.remove(el)

    pending = {"break": False}

    def para(markup="", align=None, indent=True, hanging=False, bold=False, before=None, keep=False, single=False):
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.line_spacing = 1.0 if single else 2.0  # template: w:line="480" (double)
        pf.space_before, pf.space_after = Twips(before or 0), Pt(0)
        if align is not None:
            p.alignment = align
        if hanging:
            pf.left_indent, pf.first_line_indent = Inches(0.5), Inches(-0.5)
        elif indent:
            pf.first_line_indent = Inches(0.5)
        pf.keep_with_next = keep or None
        if pending["break"]:
            pf.page_break_before, pending["break"] = True, False
        for text, b, i, code, sub in runs(markup):
            r = p.add_run(text)
            r.bold, r.italic = (b or bold) or None, i or None
            if code:
                r.font.name, r.font.size = "Courier New", Pt(11)
            if sub:
                r.font.subscript = True
        return p

    def page_break():
        # Start the next paragraph on a new page (avoids an empty page when a break lands at a page end).
        pending["break"] = True

    C = WD_ALIGN_PARAGRAPH.CENTER
    # Title page, as laid out in the template.
    para(TITLE, C, indent=False, bold=True, before=3600)
    para("", C, indent=False)
    for line in TITLE_PAGE:
        para(line, C, indent=False)
    page_break()
    para(TITLE, C, indent=False, bold=True)

    for kind, data in blocks:
        if kind == "h1":
            para(data, C, indent=False, bold=True, keep=True)
        elif kind == "h2":  # APA Level 2: flush left, bold
            para(data, indent=False, bold=True, keep=True)
        elif kind == "body":
            para(data)
        elif kind == "ref":
            para(data, indent=False, hanging=True)
        elif kind == "pagebreak":
            page_break()
        elif kind == "figure":
            para(f"<b>Figure {data['number']}</b>", indent=False, keep=True)
            para(f"<i>{data['title']}</i>", indent=False, keep=True)
            pic = para("", indent=False, keep=True, single=True)
            pic.add_run().add_picture(str(data["path"]), width=Inches(data["width"]))
            para(f"<i>Note.</i> {data.get('note') or globals().get('NOTE_FIG', '')}", indent=False)
        elif kind == "table":
            para(f"<b>Table {data['number']}</b>", indent=False, keep=True)
            para(f"<i>{data['title']}</i>", indent=False, keep=True)
            rows = data["rows"]
            t = doc.add_table(rows=len(rows), cols=len(rows[0]))
            t.alignment = WD_TABLE_ALIGNMENT.CENTER
            widths = data.get("widths") or [2.0] + [4.5 / (len(rows[0]) - 1)] * (len(rows[0]) - 1)
            t.autofit = False
            for col, w in zip(t.columns, widths):
                col.width = Inches(w)
            for ri, row in enumerate(rows):
                for ci, val in enumerate(row):
                    cell = t.cell(ri, ci)
                    cell.width = Inches(widths[ci])
                    cp = cell.paragraphs[0]
                    cp.paragraph_format.line_spacing = 1.0
                    cp.alignment = WD_ALIGN_PARAGRAPH.LEFT if ci == 0 else WD_ALIGN_PARAGRAPH.RIGHT
                    r = cp.add_run(val)
                    r.font.size = Pt(11)
                    r.bold = True if ri == 0 else None
                    # APA tables: horizontal rules only (top, under the header, bottom).
                    borders = OxmlElement("w:tcBorders")
                    for edge, on in (("top", ri == 0), ("bottom", ri in (0, len(rows) - 1))):
                        el = OxmlElement(f"w:{edge}")
                        el.set(qn("w:val"), "single" if on else "nil")
                        el.set(qn("w:sz"), "6")
                        el.set(qn("w:color"), "000000")
                        borders.append(el)
                    for edge in ("left", "right"):
                        el = OxmlElement(f"w:{edge}")
                        el.set(qn("w:val"), "nil")
                        borders.append(el)
                    cell._tc.get_or_add_tcPr().append(borders)
            para(f"<i>Note.</i> {data['note']}", indent=False)

    doc.core_properties.title = TITLE
    doc.core_properties.author = TITLE_PAGE[0]
    doc.save(path)


# ---------------------------------------------------------------- PDF, exported from the Word file by Pages
def export_pdf(docx_path: Path, pdf_path: Path) -> None:
    """Export the .docx to PDF with Apple Pages (macOS), so the PDF is the template document itself."""
    import subprocess

    app = "Pages Creator Studio" if Path("/Applications/Pages Creator Studio.app").exists() else "Pages"
    script = f'''
    tell application "{app}"
        launch
        delay 3
        set d to open (POSIX file "{docx_path.resolve()}")
        delay 3
        export d to (POSIX file "{pdf_path.resolve()}") as PDF
        close d saving no
    end tell'''
    subprocess.run(["osascript", "-e", script], check=True, timeout=180)


build_docx(project / "module_summary.docx")
export_pdf(project / "module_summary.docx", project / "module_summary.pdf")
print("wrote module_summary.docx (APA template) and module_summary.pdf (exported by Pages)")
