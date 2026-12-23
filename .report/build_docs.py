"""Turn the MDX pages into DOCX documentation volumes (zip-only output)."""
import re
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

from build import (
    AMBER, BODY_FONT, HEAD_FONT, INK, MONO_FONT, MUTED, TEAL, WHITE,
    add_field, blank, cell_borders, para_border, set_font, shade_cell,
    style_document,
)

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"

FRONTMATTER = re.compile(r"\A---\n.*?\n---\n", re.S)
CARD = re.compile(r'<Card\s+[^>]*?title="([^"]*)"[^>]*?>(.*?)</Card>', re.S)
CARD_GROUP = re.compile(r"</?CardGroup[^>]*>")
TABLE_RULE = re.compile(r"^\|[\s:\-|]+\|$")

CHAPTERS = [
    ("1-guide", "Guide", "Traceline", [
        ("Overview", "index.mdx"),
        ("What Traceline is", "guide/what-is-traceline.mdx"),
        ("Getting started", "guide/getting-started.mdx"),
        ("The demo case", "guide/demo-case.mdx"),
        ("How it works", "guide/how-it-works.mdx"),
        ("Evidence and limits", "guide/evidence-and-limits.mdx"),
    ]),
    ("2-architecture", "Architecture", "Traceline", [
        ("System overview", "architecture/index.mdx"),
        ("Graph model", "architecture/graph-model.mdx"),
        ("Search and anchoring", "architecture/search.mdx"),
        ("The dashboard", "architecture/dashboard.mdx"),
    ]),
    ("3-reference", "Reference", "Traceline", [
        ("Engine API", "reference/engine.mdx"),
        ("Schemas", "reference/schemas.mdx"),
        ("Configuration", "reference/configuration.mdx"),
        ("Project layout", "reference/project-layout.mdx"),
    ]),
]

DROP_SECTIONS = {
    "index.mdx": [("h2", "take the guide with you")],
    "reference/configuration.mdx": [("h3", "documentation site")],
    "reference/project-layout.mdx": [("h2", "documentation checks")],
}

TREE_FIXES = [
    ("├── docs/                          Blume content (MDX pages + meta.ts)",
     "├── docs/                          Documentation volumes and the report"),
    ("docs/                        This documentation site",
     "docs/                        Documentation volumes and the report"),
    ("No model is involved in this page's algorithms.",
     "No model is involved in the algorithms below."),
    ("├── blume.config.ts                Documentation site config\n", ""),
    ("├── package.json                   Documentation toolchain\n", ""),
]


def clean_text(text):
    text = FRONTMATTER.sub("", text, count=1)
    text = CARD.sub(lambda m: f"- **{m.group(1)}.** {' '.join(m.group(2).split())}", text)
    text = CARD_GROUP.sub("", text)
    text = re.sub(r"^<include>.*?</include>\s*$", "", text, flags=re.M)
    for old, new in TREE_FIXES:
        text = text.replace(old, new)
    return text


def is_block_start(line):
    s = line.strip()
    if not s:
        return True
    if s.startswith(("```", ":::", ">", "<", "|")):
        return True
    if re.match(r"^#{1,4}\s", s):
        return True
    if re.match(r"^(\s*)[-*]\s+", line) or re.match(r"^(\s*)\d+\.\s+", line):
        return True
    return False


def split_cells(line):
    body = line.strip().strip("|")
    body = body.replace("\\|", "\u00a6")
    cells = [c.strip().replace("\u00a6", "|") for c in body.split("|")]
    return cells


def parse(path):
    text = clean_text(path.read_text())
    lines = text.splitlines()
    blocks = []
    para = []
    i = 0

    def flush():
        if para:
            blocks.append(("p", " ".join(para).strip()))
            para.clear()

    while i < len(lines):
        raw = lines[i]
        s = raw.strip()

        if not s:
            flush()
            i += 1
            continue

        if s.startswith("```"):
            flush()
            lang = s[3:].strip().lower()
            i += 1
            code = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code.append(lines[i].rstrip())
                i += 1
            blocks.append(("mermaid" if lang == "mermaid" else "code", "\n".join(code)))
            i += 1
            continue

        if s.startswith(":::"):
            flush()
            m = re.match(r"^:::(\w+)(?:\[(.*?)\])?\s*$", s)
            kind = m.group(1) if m else "note"
            title = (m.group(2) if m else "") or ""
            i += 1
            inner = []
            while i < len(lines) and lines[i].strip() != ":::":
                if lines[i].strip():
                    inner.append(lines[i].strip())
                i += 1
            i += 1
            blocks.append(("note", kind, title, " ".join(inner)))
            continue

        if re.match(r"^#{1,4}\s", s):
            flush()
            level = len(s) - len(s.lstrip("#"))
            blocks.append((f"h{level}", s[level:].strip()))
            i += 1
            continue

        if s.startswith("|") and i + 1 < len(lines) and TABLE_RULE.match(lines[i + 1].strip()):
            flush()
            head = split_cells(lines[i])
            rows = []
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(split_cells(lines[i]))
                i += 1
            blocks.append(("table", head, rows))
            continue

        bullet = re.match(r"^(\s*)[-*]\s+(.*)$", raw)
        if bullet:
            flush()
            items = []
            while i < len(lines):
                if not lines[i].strip():
                    break
                m = re.match(r"^(\s*)[-*]\s+(.*)$", lines[i])
                if m:
                    level = 1 if len(m.group(1)) >= 2 else 0
                    items.append([level, m.group(2).strip()])
                    i += 1
                    continue
                if is_block_start(lines[i]) or not items:
                    break
                items[-1][1] += " " + lines[i].strip()
                i += 1
            blocks.append(("bullets", [tuple(x) for x in items]))
            continue

        numbered = re.match(r"^(\s*)\d+\.\s+(.*)$", raw)
        if numbered:
            flush()
            items = []
            while i < len(lines):
                if not lines[i].strip():
                    break
                m = re.match(r"^(\s*)\d+\.\s+(.*)$", lines[i])
                if m:
                    items.append([0, m.group(2).strip()])
                    i += 1
                    continue
                if is_block_start(lines[i]) or not items:
                    break
                items[-1][1] += " " + lines[i].strip()
                i += 1
            blocks.append(("numbered", [tuple(x) for x in items]))
            continue

        if s.startswith(">"):
            flush()
            quote = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                quote.append(lines[i].strip().lstrip(">").strip())
                i += 1
            blocks.append(("quote", " ".join(quote)))
            continue

        if s in {"---", "***"} or s.startswith("<"):
            flush()
            i += 1
            continue

        para.append(s)
        i += 1

    flush()
    return blocks


def drop_sections(blocks, rules):
    out = []
    skipping = None
    for block in blocks:
        kind = block[0]
        if kind in ("h2", "h3", "h4"):
            if skipping:
                level = int(skipping[0][1])
                if int(kind[1]) <= level:
                    skipping = None
            if not skipping:
                for rule in rules:
                    if kind == rule[0] and block[1].strip().lower().startswith(rule[1]):
                        skipping = (kind, rule[1])
                        break
            if skipping:
                continue
        elif skipping:
            continue
        out.append(block)
    return out


def scrub(blocks):
    """Drop any sentence or table row that still mentions the docs site tool."""
    out = []
    for block in blocks:
        if block[0] == "table":
            head, rows = block[1], block[2]
            rows = [r for r in rows if "blume" not in " ".join(r).lower()]
            out.append(("table", head, rows))
            continue
        if block[0] in ("p", "quote") and "blume" in block[1].lower():
            continue
        out.append(block)
    return out


TOKEN = re.compile(r"(\*\*[^*\n]+\*\*|`[^`\n]+`|\*[^*\n]+\*|\[[^\]]+\]\([^)]+\))")


DIAGRAM_SKIP = ("flowchart", "graph ", "graph\t", "classDef", "class ", "click ", "style ",
                "subgraph", "end", "%%", "direction", "linkStyle")


def diagram_lines(source):
    labels = {}
    for m in re.finditer(r'([A-Za-z][\w]*)\s*\[\s*"([^"]*)"\s*\]', source):
        labels[m.group(1)] = m.group(2)
    for m in re.finditer(r'([A-Za-z][\w]*)\s*\[([^"\]|]*)\]', source):
        labels.setdefault(m.group(1), m.group(2))
    for m in re.finditer(r"([A-Za-z][\w]*)\s*\{([^}]*)\}", source):
        labels.setdefault(m.group(1), m.group(2))
    for m in re.finditer(r"([A-Za-z][\w]*)\s*\(([^)]*)\)", source):
        labels.setdefault(m.group(1), m.group(2))

    def clean(text):
        return (text.replace("<br/>", " \u00b7 ").replace("<br>", " \u00b7 ")
                .replace('"', "").strip())

    out = []
    for raw in source.splitlines():
        line = raw.strip()
        if not line or line.startswith(DIAGRAM_SKIP):
            continue
        bare = re.sub(r"\[[^\]]*\]|\{[^}]*\}|\([^)]*\)", "", line).strip()
        m = re.match(r"^([A-Za-z][\w]*)\s*(?:-{2,3}>|-\.->|==>)\s*(?:\|([^|]*)\|)?\s*([A-Za-z][\w]*)", bare)
        if not m:
            continue
        left, edge_label, right = m.group(1), (m.group(2) or "").strip(), m.group(3)
        text = f"{clean(labels.get(left, left))}  \u2192  {clean(labels.get(right, right))}"
        if edge_label:
            text += f"   ({clean(edge_label)})"
        if text not in out:
            out.append(text)
    return out


def add_callout(doc, kind, title, body):
    warning = kind.lower() in {"warning", "caution", "danger"}
    fill = "FBF1E4" if warning else "EEF4F3"
    edge = "B45309" if warning else "0F4C4C"
    label = title or kind.capitalize()

    table = doc.add_table(rows=1, cols=1)
    table.autofit = False
    cell = table.rows[0].cells[0]
    cell.width = Cm(16.2)
    shade_cell(cell, fill)
    cell_borders(cell, left={"sz": 24, "color": edge},
                 top={"val": "nil"}, bottom={"val": "nil"}, right={"val": "nil"})
    head = cell.paragraphs[0]
    head.paragraph_format.space_after = Pt(2)
    head.paragraph_format.line_spacing = 1.0
    run = head.add_run(label.upper())
    set_font(run, HEAD_FONT, 7, True, False, AMBER if warning else TEAL)
    body_par = cell.add_paragraph()
    body_par.paragraph_format.space_after = Pt(2)
    body_par.paragraph_format.line_spacing = 1.25
    add_inline(body_par, body, size=9.3)
    blank(doc, 9)


def add_diagram(doc, source):
    lines = diagram_lines(source)
    if not lines:
        return
    body = "\n".join(lines)
    add_callout(doc, "note", "Diagram", body)


def add_inline(par, text, size=10.5, color=INK, bold=False, italic=False):
    pos = 0
    for m in TOKEN.finditer(text):
        if m.start() > pos:
            run = par.add_run(text[pos:m.start()])
            set_font(run, BODY_FONT, size, bold, italic, color)
        tok = m.group(0)
        if tok.startswith("**"):
            run = par.add_run(tok[2:-2])
            set_font(run, BODY_FONT, size, True, italic, color)
        elif tok.startswith("`"):
            run = par.add_run(tok[1:-1])
            set_font(run, MONO_FONT, size - 1.0, False, False, INK)
        elif tok.startswith("*"):
            run = par.add_run(tok[1:-1])
            set_font(run, BODY_FONT, size, bold, True, color)
        else:
            label, url = re.match(r"\[([^\]]+)\]\(([^)]+)\)", tok).groups()
            run = par.add_run(label)
            set_font(run, BODY_FONT, size, bold, italic, color)
            if url.startswith("http"):
                run = par.add_run(f" ({url})")
                set_font(run, BODY_FONT, size - 1.4, False, False, MUTED)
        pos = m.end()
    if pos < len(text):
        run = par.add_run(text[pos:])
        set_font(run, BODY_FONT, size, bold, italic, color)


def add_code_block(doc, text):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.left_indent = Cm(0.3)
    pf.right_indent = Cm(0.2)
    pf.space_before = Pt(4)
    pf.space_after = Pt(10)
    pf.line_spacing = 1.12
    pf.keep_together = True
    shade = p._p.get_or_add_pPr()
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), "F4F6F5")
    shade.insert_element_before(shd, "w:tabs", "w:spacing", "w:ind", "w:jc", "w:rPr")
    para_border(p, ("left",), sz=18, color="0F4C4C", space=6)
    run = p.add_run(text)
    set_font(run, MONO_FONT, 7.8, False, False, INK)


def add_doc_table(doc, head, rows):
    n = len(head)
    weights = []
    for c in range(n):
        sample = [len(head[c])] + [len(r[c]) if c < len(r) else 0 for r in rows[:6]]
        weights.append(max(6, min(60, max(sample))))
    total = sum(weights)
    widths = [max(2.0, 16.2 * w / total) for w in weights]
    scale = 16.2 / sum(widths)
    widths = [w * scale for w in widths]

    table = doc.add_table(rows=1, cols=n)
    table.autofit = False
    tblPr = table._tbl.tblPr
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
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
    for side, w in (("top", 60), ("bottom", 60), ("left", 90), ("right", 90)):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:w"), str(w))
        el.set(qn("w:type"), "dxa")
        margins.append(el)
    tblPr.insert_element_before(margins, "w:tblLook")

    trPr = table.rows[0]._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))

    for i, text in enumerate(head):
        cell = table.rows[0].cells[i]
        cell.width = Cm(widths[i])
        shade_cell(cell, "0F4C4C")
        cell_borders(cell, bottom={"sz": 6, "color": "0F4C4C"})
        par = cell.paragraphs[0]
        par.paragraph_format.space_after = Pt(0)
        par.paragraph_format.keep_with_next = True
        run = par.add_run(text.upper())
        set_font(run, HEAD_FONT, 7.2, True, False, WHITE)

    for row in rows:
        cells = table.add_row().cells
        for i in range(n):
            text = row[i] if i < len(row) else ""
            cells[i].width = Cm(widths[i])
            par = cells[i].paragraphs[0]
            par.paragraph_format.space_after = Pt(0)
            par.paragraph_format.line_spacing = 1.12
            par.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
            add_inline(par, text, size=8.2)
    blank(doc, 8)


def add_cover(doc, volume, volume_no, chapter_count):
    blank(doc, 96)
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(4)
    run = p.add_run("TRACELINE   ·   DOCUMENTATION")
    set_font(run, HEAD_FONT, 8.5, True, False, TEAL)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(26)
    p.paragraph_format.space_after = Pt(4)
    run = p.add_run(volume)
    set_font(run, HEAD_FONT, 34, True, False, INK)

    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(16)
    run = p.add_run(f"Volume {volume_no} of 3")
    set_font(run, HEAD_FONT, 13, False, False, TEAL)

    rule = doc.add_paragraph()
    rule.paragraph_format.space_after = Pt(16)
    para_border(rule, ("bottom",), sz=12, color="0F4C4C", space=1)
    rule.paragraph_format.right_indent = Cm(10.5)

    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(6)
    run = p.add_run(f"{chapter_count} chapters, written from the source.")
    set_font(run, BODY_FONT, 10.5, False, False, INK)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(230)
    p.paragraph_format.space_after = Pt(0)
    run = p.add_run("Traceline is a research prototype. The bundled case is synthetic.")
    set_font(run, BODY_FONT, 9, False, True, MUTED)
    doc.add_page_break()


def add_contents(doc, titles):
    h = doc.add_heading("Contents", level=1)
    para_border(h, ("bottom",), sz=6, color="C9D2D8", space=5)
    for i, title in enumerate(titles, start=1):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(5)
        p.paragraph_format.line_spacing = 1.15
        run = p.add_run(f"{i}   ")
        set_font(run, HEAD_FONT, 9, True, False, TEAL)
        run = p.add_run(title)
        set_font(run, BODY_FONT, 10.5, False, False, INK)
    doc.add_page_break()


def render_blocks(doc, blocks):
    first_h1 = True
    for block in blocks:
        kind = block[0]
        if kind == "h1":
            if first_h1:
                first_h1 = False
                continue
            h = doc.add_heading(re.sub(r"[`*]", "", block[1]), level=2)
            para_border(h, ("bottom",), sz=4, color="E3E8EA", space=3)
        elif kind == "h2":
            doc.add_heading(re.sub(r"[`*]", "", block[1]), level=2)
        elif kind in ("h3", "h4"):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.keep_with_next = True
            run = p.add_run(re.sub(r"[`*]", "", block[1]))
            set_font(run, HEAD_FONT, 9.5, True, False, TEAL)
        elif kind == "p":
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(7)
            add_inline(p, block[1])
        elif kind == "bullets":
            for level, item in block[1]:
                style = "List Bullet" if level == 0 else "List Bullet 2"
                p = doc.add_paragraph(style=style)
                p.paragraph_format.space_after = Pt(3)
                p.paragraph_format.line_spacing = 1.22
                p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
                add_inline(p, item, size=10.2)
            blank(doc, 4)
        elif kind == "numbered":
            for _, item in block[1]:
                p = doc.add_paragraph(style="List Number")
                p.paragraph_format.space_after = Pt(3)
                p.paragraph_format.line_spacing = 1.22
                p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
                add_inline(p, item, size=10.2)
            blank(doc, 4)
        elif kind == "quote":
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.5)
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(10)
            para_border(p, ("left",), sz=18, color="0F4C4C", space=8)
            add_inline(p, block[1], size=10.5, color=TEAL, italic=True)
        elif kind == "code":
            add_code_block(doc, block[1])
        elif kind == "note":
            add_callout(doc, block[1], block[2], block[3])
        elif kind == "mermaid":
            add_diagram(doc, block[1])
        elif kind == "table":
            if block[2]:
                add_doc_table(doc, block[1], block[2])


def page_setup(doc, volume):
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

    hp = sec.header.paragraphs[0]
    hp.paragraph_format.tab_stops.add_tab_stop(Cm(16.2), WD_ALIGN_PARAGRAPH.RIGHT)
    run = hp.add_run("Traceline documentation")
    set_font(run, HEAD_FONT, 8, True, False, TEAL)
    run = hp.add_run(f"\t{volume}")
    set_font(run, HEAD_FONT, 8, False, False, MUTED)
    para_border(hp, ("bottom",), sz=4, color="C9D2D8", space=5)

    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = fp.add_run("Page ")
    set_font(run, HEAD_FONT, 8, False, False, MUTED)
    add_field(fp, " PAGE ")
    run = fp.add_run(" of ")
    set_font(run, HEAD_FONT, 8, False, False, MUTED)
    add_field(fp, " NUMPAGES ", "1")
    for run in fp.runs:
        set_font(run, HEAD_FONT, 8, False, False, MUTED)

    _ = sec.first_page_header.paragraphs[0]
    _ = sec.first_page_footer.paragraphs[0]


def build_volume(volume_no, stem, volume, title_prefix, chapters, out_dir):
    doc = Document()
    style_document(doc)
    page_setup(doc, volume)
    add_cover(doc, volume, volume_no, len(chapters))
    add_contents(doc, [t for t, _ in chapters])

    for index, (title, rel) in enumerate(chapters):
        path = DOCS / rel
        blocks = parse(path)
        rules = DROP_SECTIONS.get(rel, [])
        if rules:
            blocks = drop_sections(blocks, rules)
        blocks = scrub(blocks)

        if index:
            doc.add_page_break()
        h = doc.add_heading(f"{index + 1}  {title}", level=1)
        para_border(h, ("bottom",), sz=6, color="C9D2D8", space=5)
        render_blocks(doc, blocks)

    path = Path(out_dir) / f"{stem}.docx"
    doc.save(path)
    return path


def build_all(out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for i, (stem, volume, prefix, chapters) in enumerate(CHAPTERS, start=1):
        paths.append(build_volume(i, stem, volume, prefix, chapters, out))
    return paths


if __name__ == "__main__":
    for p in build_all("/tmp/docs_out"):
        print(p, p.stat().st_size // 1024, "KB")
