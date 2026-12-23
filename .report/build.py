"""Build the course report as a DOCX."""
import datetime
from docx import Document
from docx.shared import Pt, Cm, RGBColor, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

from content import BLOCKS as S1
from content2 import EXTRA as S4
from content_code import BLOCKS as S2
from content_decisions import BLOCKS as S3

INK = RGBColor(0x1A, 0x1A, 0x1A)
MUTED = RGBColor(0x5B, 0x66, 0x70)
TEAL = RGBColor(0x0F, 0x4C, 0x4C)
AMBER = RGBColor(0xB4, 0x53, 0x09)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

BODY_FONT = "Georgia"
HEAD_FONT = "Trebuchet MS"
MONO_FONT = "Consolas"


def set_font(run, name=None, size=None, bold=None, italic=None, color=None):
    if name:
        run.font.name = name
        rpr = run._element.get_or_add_rPr()
        rfonts = rpr.find(qn("w:rFonts"))
        if rfonts is None:
            rfonts = OxmlElement("w:rFonts")
            rpr.append(rfonts)
        for attr in ("w:ascii", "w:hAnsi", "w:cs"):
            rfonts.set(qn(attr), name)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color is not None:
        run.font.color.rgb = color


PPR_AFTER_BDR = ("w:shd", "w:tabs", "w:spacing", "w:ind", "w:jc", "w:rPr", "w:sectPr")
PPR_AFTER_SHD = ("w:tabs", "w:spacing", "w:ind", "w:jc", "w:rPr", "w:sectPr")
TCPR_AFTER_BDR = ("w:shd", "w:noWrap", "w:tcMar", "w:vAlign", "w:hideMark")
TCPR_AFTER_SHD = ("w:noWrap", "w:tcMar", "w:vAlign", "w:hideMark")


def para_border(par, sides=("bottom",), sz=6, color="0F4C4C", space=4):
    pPr = par._p.get_or_add_pPr()
    pBdr = pPr.find(qn("w:pBdr"))
    if pBdr is None:
        pBdr = OxmlElement("w:pBdr")
        pPr.insert_element_before(pBdr, *PPR_AFTER_BDR)
    for side in sides:
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), str(sz))
        el.set(qn("w:space"), str(space))
        el.set(qn("w:color"), color)
        pBdr.append(el)


def shade_paragraph(par, fill="F4F6F5"):
    pPr = par._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    pPr.insert_element_before(shd, *PPR_AFTER_SHD)


def shade_cell(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.insert_element_before(shd, *TCPR_AFTER_SHD)


def cell_borders(cell, **edges):
    tcPr = cell._tc.get_or_add_tcPr()
    borders = tcPr.find(qn("w:tcBorders"))
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tcPr.insert_element_before(borders, *TCPR_AFTER_BDR)
    for edge, spec in edges.items():
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), spec.get("val", "single"))
        el.set(qn("w:sz"), str(spec.get("sz", 4)))
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), spec.get("color", "D9D9D9"))
        borders.append(el)


def add_field(par, instr, placeholder="1"):
    run = par.add_run()
    fld = OxmlElement("w:fldChar")
    fld.set(qn("w:fldCharType"), "begin")
    run._r.append(fld)

    run2 = par.add_run()
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = instr
    run2._r.append(it)

    run3 = par.add_run()
    fld2 = OxmlElement("w:fldChar")
    fld2.set(qn("w:fldCharType"), "separate")
    run3._r.append(fld2)

    run4 = par.add_run(placeholder)
    run5 = par.add_run()
    fld3 = OxmlElement("w:fldChar")
    fld3.set(qn("w:fldCharType"), "end")
    run5._r.append(fld3)


def blank(doc, points=6):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.line_spacing = Pt(points)
    return p


def style_document(doc):
    st = doc.styles["Normal"]
    st.font.name = BODY_FONT
    st.font.size = Pt(10.5)
    st.font.color.rgb = INK
    rpr = st.element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.append(rf)
    for attr in ("w:ascii", "w:hAnsi", "w:cs"):
        rf.set(qn(attr), BODY_FONT)
    pf = st.paragraph_format
    pf.space_after = Pt(7)
    pf.line_spacing = 1.32
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    for name, size, color, before, after in (("Heading 1", 15.5, TEAL, 20, 8),
                                             ("Heading 2", 11.5, INK, 13, 3)):
        h = doc.styles[name]
        h.font.name = HEAD_FONT
        h.font.size = Pt(size)
        h.font.bold = True
        h.font.color.rgb = color
        h.font.italic = False
        hr = h.element.get_or_add_rPr()
        hf = hr.find(qn("w:rFonts"))
        if hf is None:
            hf = OxmlElement("w:rFonts")
            hr.append(hf)
        for attr in ("w:ascii", "w:hAnsi", "w:cs"):
            hf.set(qn(attr), HEAD_FONT)
        for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            if hf.get(qn(attr)) is not None:
                del hf.attrib[qn(attr)]
        h.paragraph_format.space_before = Pt(before)
        h.paragraph_format.space_after = Pt(after)
        h.paragraph_format.keep_with_next = True
        h.paragraph_format.line_spacing = 1.1
        h.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT


def setup_page(doc):
    sec = doc.sections[0]
    sec.page_width = Cm(21)
    sec.page_height = Cm(29.7)
    sec.left_margin = Cm(2.4)
    sec.right_margin = Cm(2.4)
    sec.top_margin = Cm(2.2)
    sec.bottom_margin = Cm(2.2)
    sec.header_distance = Cm(1.1)
    sec.footer_distance = Cm(1.0)
    sec.different_first_page_header_footer = True
    _ = sec.first_page_header.paragraphs[0]
    ff = sec.first_page_footer.paragraphs[0]
    ff.paragraph_format.space_before = Pt(4)
    ff.paragraph_format.right_indent = Cm(7.5)
    para_border(ff, ("top",), sz=4, color="C9D2D8", space=6)
    fr = ff.add_run("Prototype · not a production system")
    set_font(fr, HEAD_FONT, 7.5, False, False, MUTED)

    # running header
    hp = sec.header.paragraphs[0]
    hp.paragraph_format.space_after = Pt(4)
    hp.paragraph_format.tab_stops.add_tab_stop(Cm(16.2), WD_ALIGN_PARAGRAPH.RIGHT)
    r = hp.add_run("Traceline")
    set_font(r, HEAD_FONT, 8, True, False, TEAL)
    r = hp.add_run("\tCMPC-5207 · Course project")
    set_font(r, HEAD_FONT, 8, False, False, MUTED)
    para_border(hp, ("bottom",), sz=4, color="C9D2D8", space=5)

    # footer
    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = fp.add_run("Page ")
    set_font(r, HEAD_FONT, 8, False, False, MUTED)
    add_field(fp, " PAGE ")
    r = fp.add_run(" of ")
    set_font(r, HEAD_FONT, 8, False, False, MUTED)
    add_field(fp, " NUMPAGES ", "1")
    for run in fp.runs:
        set_font(run, HEAD_FONT, 8, False, False, MUTED)


def title_page(doc):
    blank(doc, 40)
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run("CMPC-5207   ·   ARTIFICIAL INTELLIGENCE")
    set_font(r, HEAD_FONT, 8.5, True, False, TEAL)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(70)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.0
    r = p.add_run("Traceline")
    set_font(r, HEAD_FONT, 40, True, False, INK)

    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(14)
    p.paragraph_format.line_spacing = 1.15
    r = p.add_run("A graph-based question answering system\nwith verifiable answers")
    set_font(r, HEAD_FONT, 17, False, False, TEAL)

    rule = doc.add_paragraph()
    rule.paragraph_format.space_before = Pt(2)
    rule.paragraph_format.space_after = Pt(18)
    para_border(rule, ("bottom",), sz=12, color="0F4C4C", space=1)
    rule.paragraph_format.right_indent = Cm(10.5)

    for label, value in (("AUTHOR", "Faseeh ur Rehman"),
                         ("COURSE", "CMPC-5207 Artificial Intelligence"),
                         ("DATE", "December 2026")):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(7)
        p.paragraph_format.line_spacing = 1.1
        r = p.add_run(label + "   ")
        set_font(r, HEAD_FONT, 7.5, True, False, MUTED)
        r = p.add_run(value)
        set_font(r, BODY_FONT, 10.5, False, False, INK)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(150)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.4
    p.paragraph_format.right_indent = Cm(3.2)
    r = p.add_run("This report describes a prototype that turns documents into a graph, answers connection "
                  "questions by searching it, and checks every citation in the answer against the evidence it "
                  "was given. The demo dataset is synthetic.")
    set_font(r, BODY_FONT, 9.5, False, True, MUTED)



def add_table(doc, head, rows, widths_cm):
    table = doc.add_table(rows=1, cols=len(head))
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    table.autofit = False
    tblPr = table._tbl.tblPr

    borders = OxmlElement("w:tblBorders")
    for edge, val in (("top", "nil"), ("left", "nil"), ("bottom", "nil"),
                      ("right", "nil"), ("insideV", "nil")):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), val)
        borders.append(el)
    inside = OxmlElement("w:insideH")
    inside.set(qn("w:val"), "single")
    inside.set(qn("w:sz"), "4")
    inside.set(qn("w:color"), "E3E8EA")
    borders.append(inside)
    tblPr.insert_element_before(borders, "w:shd", "w:tblLayout", "w:tblCellMar", "w:tblLook")

    margins = OxmlElement("w:tblCellMar")
    for side, w in (("top", 70), ("bottom", 70), ("left", 90), ("right", 90)):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:w"), str(w))
        el.set(qn("w:type"), "dxa")
        margins.append(el)
    tblPr.insert_element_before(margins, "w:tblLook")

    trPr = table.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader")
    trPr.append(th)

    hdr = table.rows[0].cells
    for i, text in enumerate(head):
        hdr[i].width = Cm(widths_cm[i])
        shade_cell(hdr[i], "0F4C4C")
        cell_borders(hdr[i], bottom={"sz": 6, "color": "0F4C4C"})
        par = hdr[i].paragraphs[0]
        par.paragraph_format.space_after = Pt(0)
        par.paragraph_format.keep_with_next = True
        r = par.add_run(text.upper())
        set_font(r, HEAD_FONT, 7.5, True, False, WHITE)

    for row in rows:
        cells = table.add_row().cells
        for i, text in enumerate(row):
            cells[i].width = Cm(widths_cm[i])
            par = cells[i].paragraphs[0]
            par.paragraph_format.space_after = Pt(0)
            par.paragraph_format.line_spacing = 1.15
            par.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
            mono = head[i].strip().lower() in {"edges", "call"}
            body_size = 8.5 if len(head) >= 5 else 8.8
            r = par.add_run(text)
            set_font(r, MONO_FONT if mono else BODY_FONT, 7.4 if mono else body_size, False, False, INK)

    blank(doc, 10)
    return table


def add_note(doc, label, text):
    table = doc.add_table(rows=1, cols=1)
    table.autofit = False
    cell = table.rows[0].cells[0]
    cell.width = Cm(16.2)
    shade_cell(cell, "EEF4F3")
    cell_borders(cell, left={"sz": 24, "color": "0F4C4C"},
                 top={"val": "nil"}, bottom={"val": "nil"}, right={"val": "nil"})
    par = cell.paragraphs[0]
    par.paragraph_format.space_after = Pt(2)
    par.paragraph_format.line_spacing = 1.0
    r = par.add_run(label.upper())
    set_font(r, HEAD_FONT, 7, True, False, TEAL)
    p2 = cell.add_paragraph()
    p2.paragraph_format.space_after = Pt(2)
    p2.paragraph_format.line_spacing = 1.25
    p2.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = p2.add_run(text)
    set_font(r, BODY_FONT, 9.3, False, False, INK)
    blank(doc, 10)


def add_quote(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.5)
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(12)
    p.paragraph_format.line_spacing = 1.25
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    para_border(p, ("left",), sz=18, color="0F4C4C", space=8)
    r = p.add_run(text)
    set_font(r, BODY_FONT, 11.5, False, True, TEAL)


def add_code(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.3)
    p.paragraph_format.right_indent = Cm(0.6)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(10)
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.keep_together = True
    shade_paragraph(p, "F4F6F5")
    para_border(p, ("left",), sz=18, color="0F4C4C", space=6)
    r = p.add_run(text)
    set_font(r, MONO_FONT, 8.4, False, False, INK)


def add_figure(doc, path, caption):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(3)
    p.add_run().add_picture(path, width=Cm(16.2))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_after = Pt(14)
    cap.paragraph_format.line_spacing = 1.15
    r = cap.add_run(caption)
    set_font(r, BODY_FONT, 8.3, False, True, MUTED)


def render(doc, blocks):
    first_after_heading = False
    for block in blocks:
        kind = block[0]
        if kind == "h1":
            h = doc.add_heading(block[1], level=1)
            para_border(h, ("bottom",), sz=6, color="C9D2D8", space=5)
            first_after_heading = True
        elif kind == "h2":
            doc.add_heading(block[1], level=2)
            first_after_heading = True
        elif kind in ("p", "lead"):
            par = doc.add_paragraph()
            if kind == "lead":
                par.paragraph_format.space_before = Pt(2)
                par.paragraph_format.space_after = Pt(9)
                par.paragraph_format.line_spacing = 1.3
                r = par.add_run(block[1])
                set_font(r, BODY_FONT, 11.2, False, False, INK)
            else:
                r = par.add_run(block[1])
                set_font(r, BODY_FONT, 10.5, False, False, INK)
            first_after_heading = False
        elif kind == "bullets":
            for item in block[1]:
                par = doc.add_paragraph(style="List Bullet")
                par.paragraph_format.space_after = Pt(3)
                par.paragraph_format.line_spacing = 1.25
                par.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
                r = par.add_run(item)
                set_font(r, BODY_FONT, 10.2, False, False, INK)
            blank(doc, 6)
        elif kind == "numbered":
            for item in block[1]:
                par = doc.add_paragraph(style="List Number")
                par.paragraph_format.space_after = Pt(3)
                par.paragraph_format.line_spacing = 1.25
                par.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
                r = par.add_run(item)
                set_font(r, BODY_FONT, 10.2, False, False, INK)
            blank(doc, 6)
        elif kind == "quote":
            add_quote(doc, block[1])
        elif kind == "note":
            add_note(doc, block[1], block[2])
        elif kind == "code":
            add_code(doc, block[1])
        elif kind == "fig":
            add_figure(doc, block[1], block[2])
        elif kind == "table":
            add_table(doc, block[1], block[2], block[3])
        elif kind == "pagebreak":
            doc.add_page_break()


def main(out):
    doc = Document()
    style_document(doc)
    setup_page(doc)
    title_page(doc)
    doc.add_page_break()
    render(doc, S1 + S2 + S3 + S4)

    core = doc.core_properties
    core.title = "Traceline: a graph-based question answering system with verifiable answers"
    core.subject = "CMPC-5207 Artificial Intelligence course project"
    core.author = "Faseeh ur Rehman"
    core.keywords = "graph search, RAG, verification, uniform-cost search, BM25"
    core.comments = "Course report. Demo data is synthetic."
    core.created = datetime.datetime(2026, 12, 17)

    doc.save(out)
    print("saved", out)


if __name__ == "__main__":
    main("/home/user/traceline/public/traceline-report.docx")
