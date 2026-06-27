from __future__ import annotations

import argparse
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Mm, Pt, RGBColor


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = PROJECT_ROOT / "templates" / "review3_template.docx"
DEFAULT_OUTPUT = PROJECT_ROOT / "Review_3_Project_Report_Filled.docx"
DEFAULT_DIAGRAM = Path(tempfile.gettempdir()) / "review3_architecture.png"

NAVY = "17365D"
BLUE = "1F4E79"
LIGHT_BLUE = "D9EAF7"
PALE_BLUE = "EEF5FA"
LIGHT_GREY = "F2F2F2"
MID_GREY = "D9E1F2"
WHITE = "FFFFFF"
BLACK = "000000"


def set_run_font(
    run,
    *,
    name: str = "Times New Roman",
    size: float = 11,
    bold: bool | None = None,
    italic: bool | None = None,
    color: str = BLACK,
) -> None:
    run.font.name = name
    run._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), name)
    run._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), name)
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    run.font.color.rgb = RGBColor.from_string(color)


def add_style(doc: Document, name: str, base: str | None = None):
    if name in doc.styles:
        return doc.styles[name]
    style = doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
    if base and base in doc.styles:
        style.base_style = doc.styles[base]
    return style


def create_numbering_definition(doc: Document, *, bullet: bool) -> int:
    numbering = doc.part.numbering_part.element
    abstract_ids = [
        int(node.get(qn("w:abstractNumId")))
        for node in numbering.findall(qn("w:abstractNum"))
    ]
    num_ids = [
        int(node.get(qn("w:numId")))
        for node in numbering.findall(qn("w:num"))
    ]
    abstract_id = max(abstract_ids, default=-1) + 1
    num_id = max(num_ids, default=0) + 1

    abstract = OxmlElement("w:abstractNum")
    abstract.set(qn("w:abstractNumId"), str(abstract_id))
    multi_level = OxmlElement("w:multiLevelType")
    multi_level.set(qn("w:val"), "singleLevel")
    abstract.append(multi_level)

    level = OxmlElement("w:lvl")
    level.set(qn("w:ilvl"), "0")
    start = OxmlElement("w:start")
    start.set(qn("w:val"), "1")
    level.append(start)
    num_fmt = OxmlElement("w:numFmt")
    num_fmt.set(qn("w:val"), "bullet" if bullet else "decimal")
    level.append(num_fmt)
    level_text = OxmlElement("w:lvlText")
    level_text.set(qn("w:val"), "•" if bullet else "%1.")
    level.append(level_text)
    level_justification = OxmlElement("w:lvlJc")
    level_justification.set(qn("w:val"), "left")
    level.append(level_justification)
    paragraph_properties = OxmlElement("w:pPr")
    indentation = OxmlElement("w:ind")
    indentation.set(qn("w:left"), "520")
    indentation.set(qn("w:hanging"), "260")
    paragraph_properties.append(indentation)
    level.append(paragraph_properties)
    if bullet:
        run_properties = OxmlElement("w:rPr")
        fonts = OxmlElement("w:rFonts")
        fonts.set(qn("w:ascii"), "Symbol")
        fonts.set(qn("w:hAnsi"), "Symbol")
        run_properties.append(fonts)
        level.append(run_properties)
    abstract.append(level)
    numbering.append(abstract)

    number = OxmlElement("w:num")
    number.set(qn("w:numId"), str(num_id))
    abstract_ref = OxmlElement("w:abstractNumId")
    abstract_ref.set(qn("w:val"), str(abstract_id))
    number.append(abstract_ref)
    numbering.append(number)
    return num_id


def attach_numbering(style, num_id: int) -> None:
    paragraph_properties = style.element.get_or_add_pPr()
    num_properties = paragraph_properties.find(qn("w:numPr"))
    if num_properties is None:
        num_properties = OxmlElement("w:numPr")
        paragraph_properties.append(num_properties)
    ilvl = OxmlElement("w:ilvl")
    ilvl.set(qn("w:val"), "0")
    num_properties.append(ilvl)
    num_id_node = OxmlElement("w:numId")
    num_id_node.set(qn("w:val"), str(num_id))
    num_properties.append(num_id_node)


def configure_styles(doc: Document) -> None:
    body = add_style(doc, "Report Body")
    body.font.name = "Times New Roman"
    body._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), "Times New Roman")
    body._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), "Times New Roman")
    body.font.size = Pt(11)
    body.paragraph_format.line_spacing = 1.15
    body.paragraph_format.space_after = Pt(6)
    body.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    heading1 = add_style(doc, "Report Heading 1")
    heading1.font.name = "Times New Roman"
    heading1._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), "Times New Roman")
    heading1._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), "Times New Roman")
    heading1.font.size = Pt(16)
    heading1.font.bold = True
    heading1.font.color.rgb = RGBColor.from_string(NAVY)
    heading1.paragraph_format.space_before = Pt(6)
    heading1.paragraph_format.space_after = Pt(10)
    heading1.paragraph_format.keep_with_next = True

    heading2 = add_style(doc, "Report Heading 2")
    heading2.font.name = "Times New Roman"
    heading2._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), "Times New Roman")
    heading2._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), "Times New Roman")
    heading2.font.size = Pt(13)
    heading2.font.bold = True
    heading2.font.color.rgb = RGBColor.from_string(BLUE)
    heading2.paragraph_format.space_before = Pt(8)
    heading2.paragraph_format.space_after = Pt(5)
    heading2.paragraph_format.keep_with_next = True

    heading3 = add_style(doc, "Report Heading 3")
    heading3.font.name = "Times New Roman"
    heading3._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), "Times New Roman")
    heading3._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), "Times New Roman")
    heading3.font.size = Pt(11.5)
    heading3.font.bold = True
    heading3.font.color.rgb = RGBColor.from_string(BLACK)
    heading3.paragraph_format.space_before = Pt(6)
    heading3.paragraph_format.space_after = Pt(3)
    heading3.paragraph_format.keep_with_next = True

    caption = add_style(doc, "Report Caption")
    caption.font.name = "Times New Roman"
    caption._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), "Times New Roman")
    caption._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), "Times New Roman")
    caption.font.size = Pt(9)
    caption.font.italic = True
    caption.font.color.rgb = RGBColor.from_string("555555")
    caption.paragraph_format.space_before = Pt(3)
    caption.paragraph_format.space_after = Pt(8)
    caption.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER

    number_style = add_style(doc, "Report Number")
    number_style.font.name = "Times New Roman"
    number_style._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), "Times New Roman")
    number_style._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), "Times New Roman")
    number_style.font.size = Pt(11)
    number_style.paragraph_format.line_spacing = 1.1
    number_style.paragraph_format.space_after = Pt(4)
    attach_numbering(number_style, create_numbering_definition(doc, bullet=False))

    bullet_style = add_style(doc, "Report Bullet")
    bullet_style.font.name = "Times New Roman"
    bullet_style._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), "Times New Roman")
    bullet_style._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), "Times New Roman")
    bullet_style.font.size = Pt(11)
    bullet_style.paragraph_format.line_spacing = 1.1
    bullet_style.paragraph_format.space_after = Pt(3)
    attach_numbering(bullet_style, create_numbering_definition(doc, bullet=True))


def remove_template_content(doc: Document) -> None:
    anchor = next(
        paragraph
        for paragraph in doc.paragraphs
        if paragraph.text.strip().startswith("1. Introduction:")
    )
    body = doc._body._element
    children = list(body)
    start = children.index(anchor._element)
    for child in children[start:]:
        if child.tag != qn("w:sectPr"):
            body.remove(child)


def copy_page_geometry(source, target) -> None:
    target.page_width = source.page_width
    target.page_height = source.page_height
    target.top_margin = source.top_margin
    target.bottom_margin = source.bottom_margin
    target.left_margin = source.left_margin
    target.right_margin = source.right_margin
    target.header_distance = source.header_distance
    target.footer_distance = source.footer_distance


def set_landscape(section) -> None:
    width, height = section.page_width, section.page_height
    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width = height
    section.page_height = width


def set_portrait(section, reference) -> None:
    section.orientation = WD_ORIENT.PORTRAIT
    section.page_width = Mm(210)
    section.page_height = Mm(297)
    section.top_margin = reference.top_margin
    section.bottom_margin = reference.bottom_margin
    section.left_margin = reference.left_margin
    section.right_margin = reference.right_margin
    section.header_distance = reference.header_distance
    section.footer_distance = reference.footer_distance


def add_heading(doc: Document, text: str, level: int = 1):
    style = {1: "Report Heading 1", 2: "Report Heading 2", 3: "Report Heading 3"}[level]
    paragraph = doc.add_paragraph(style=style)
    paragraph.add_run(text)
    return paragraph


def add_body(doc: Document, text: str, *, bold_lead: str | None = None):
    paragraph = doc.add_paragraph(style="Report Body")
    if bold_lead and text.startswith(bold_lead):
        lead = paragraph.add_run(bold_lead)
        set_run_font(lead, bold=True)
        rest = paragraph.add_run(text[len(bold_lead) :])
        set_run_font(rest)
    else:
        run = paragraph.add_run(text)
        set_run_font(run)
    return paragraph


def add_bullet(doc: Document, text: str):
    paragraph = doc.add_paragraph(style="Report Bullet")
    paragraph.paragraph_format.space_after = Pt(3)
    paragraph.paragraph_format.line_spacing = 1.1
    run = paragraph.add_run(text)
    set_run_font(run)
    return paragraph


def set_paragraph_numbering(paragraph, num_id: int) -> None:
    paragraph_properties = paragraph._p.get_or_add_pPr()
    num_properties = paragraph_properties.find(qn("w:numPr"))
    if num_properties is None:
        num_properties = OxmlElement("w:numPr")
        paragraph_properties.append(num_properties)
    ilvl = OxmlElement("w:ilvl")
    ilvl.set(qn("w:val"), "0")
    num_properties.append(ilvl)
    num_id_node = OxmlElement("w:numId")
    num_id_node.set(qn("w:val"), str(num_id))
    num_properties.append(num_id_node)


def add_numbered(doc: Document, text: str, *, num_id: int):
    paragraph = doc.add_paragraph(style="Report Number")
    set_paragraph_numbering(paragraph, num_id)
    paragraph.paragraph_format.space_after = Pt(4)
    paragraph.paragraph_format.line_spacing = 1.1
    run = paragraph.add_run(text)
    set_run_font(run)
    return paragraph


def set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_margins(cell, top=90, start=90, bottom=90, end=90) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for margin, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{margin}"))
        if node is None:
            node = OxmlElement(f"w:{margin}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_cell_width(cell, width_inches: float) -> None:
    width_dxa = int(width_inches * 1440)
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_w = tc_pr.find(qn("w:tcW"))
    if tc_w is None:
        tc_w = OxmlElement("w:tcW")
        tc_pr.append(tc_w)
    tc_w.set(qn("w:w"), str(width_dxa))
    tc_w.set(qn("w:type"), "dxa")


def set_table_width(table, widths: list[float]) -> None:
    table.autofit = False
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_pr = table._tbl.tblPr
    tbl_w = tbl_pr.find(qn("w:tblW"))
    if tbl_w is None:
        tbl_w = OxmlElement("w:tblW")
        tbl_pr.append(tbl_w)
    tbl_w.set(qn("w:w"), str(int(sum(widths) * 1440)))
    tbl_w.set(qn("w:type"), "dxa")

    grid = table._tbl.tblGrid
    for child in list(grid):
        grid.remove(child)
    for width in widths:
        grid_col = OxmlElement("w:gridCol")
        grid_col.set(qn("w:w"), str(int(width * 1440)))
        grid.append(grid_col)

    for row in table.rows:
        for index, cell in enumerate(row.cells):
            set_cell_width(cell, widths[index])
            set_cell_margins(cell)


def repeat_table_header(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)


def keep_row_together(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    cant_split = OxmlElement("w:cantSplit")
    tr_pr.append(cant_split)


def set_cell_text(
    cell,
    text: str,
    *,
    size: float = 9,
    bold: bool = False,
    color: str = BLACK,
    align=WD_ALIGN_PARAGRAPH.LEFT,
) -> None:
    cell.text = ""
    paragraph = cell.paragraphs[0]
    paragraph.alignment = align
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.line_spacing = 1.0
    run = paragraph.add_run(text)
    set_run_font(run, size=size, bold=bold, color=color)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def add_table(
    doc: Document,
    headers: list[str],
    rows: list[list[str]],
    widths: list[float],
    *,
    font_size: float = 9,
    header_size: float = 8.5,
    first_col_bold: bool = False,
):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    set_table_width(table, widths)
    repeat_table_header(table.rows[0])
    keep_row_together(table.rows[0])

    for index, header in enumerate(headers):
        set_cell_text(
            table.rows[0].cells[index],
            header,
            size=header_size,
            bold=True,
            color=WHITE,
            align=WD_ALIGN_PARAGRAPH.CENTER,
        )
        set_cell_shading(table.rows[0].cells[index], NAVY)

    for row_index, values in enumerate(rows):
        row = table.add_row()
        keep_row_together(row)
        for column_index, value in enumerate(values):
            set_cell_text(
                row.cells[column_index],
                value,
                size=font_size,
                bold=first_col_bold and column_index == 0,
            )
            if row_index % 2 == 1:
                set_cell_shading(row.cells[column_index], PALE_BLUE)
    set_table_width(table, widths)
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.space_after = Pt(2)
    return table


def add_callout(doc: Document, title: str, text: str) -> None:
    table = doc.add_table(rows=1, cols=1)
    table.style = "Table Grid"
    set_table_width(table, [6.2])
    keep_row_together(table.rows[0])
    cell = table.cell(0, 0)
    set_cell_shading(cell, LIGHT_BLUE)
    set_cell_margins(cell, top=140, start=160, bottom=140, end=160)
    cell.text = ""
    paragraph = cell.paragraphs[0]
    paragraph.paragraph_format.space_after = Pt(0)
    title_run = paragraph.add_run(f"{title}: ")
    set_run_font(title_run, bold=True, color=NAVY)
    body_run = paragraph.add_run(text)
    set_run_font(body_run)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def load_font(size: int, bold: bool = False):
    candidates = [
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
        if bold
        else "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/Supplemental/Helvetica.ttc",
    ]
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size=size)
        except OSError:
            continue
    return ImageFont.load_default()


def draw_centered_multiline(draw, box, text, font, fill, spacing=8) -> None:
    left, top, right, bottom = box
    bbox = draw.multiline_textbbox((0, 0), text, font=font, spacing=spacing, align="center")
    width = bbox[2] - bbox[0]
    height = bbox[3] - bbox[1]
    x = left + (right - left - width) / 2
    y = top + (bottom - top - height) / 2
    draw.multiline_text((x, y), text, font=font, fill=fill, spacing=spacing, align="center")


def create_architecture_diagram(path: Path) -> None:
    canvas = Image.new("RGB", (1800, 1040), "#F7FAFC")
    draw = ImageDraw.Draw(canvas)
    title_font = load_font(46, bold=True)
    stage_font = load_font(27, bold=True)
    body_font = load_font(22)
    small_font = load_font(19)

    draw.text((90, 55), "Implemented Research Architecture", font=title_font, fill="#17365D")
    draw.text(
        (92, 118),
        "Validated text modelling is kept separate from exploratory network transfer.",
        font=body_font,
        fill="#526777",
    )

    boxes = [
        (80, 220, 390, 430, "#D9EAF7", "1  DATA SOURCES", "Dreaddit labelled split\nReddit mental-health corpus"),
        (465, 220, 775, 430, "#E8F3EC", "2  PREPARATION", "Cleaning and normalization\nSalted user anonymization"),
        (850, 220, 1160, 430, "#FFF2CC", "3  CONTENT MINING", "TF-IDF model benchmark\nStress probability and terms"),
        (1235, 220, 1545, 430, "#FCE4D6", "4  USER SIGNALS", "Sentiment and indicators\nUser-level aggregation"),
        (270, 585, 600, 815, "#E4DFEC", "5  NETWORK LAYER", "User-community affiliation graph\nCommunity overlap"),
        (735, 585, 1065, 815, "#DDEBF7", "6  GRAPH ANALYTICS", "PageRank, HITS, betweenness\nParticipation entropy"),
        (1200, 585, 1530, 815, "#E2F0D9", "7  RESEARCH OUTPUT", "Bridge-Risk Index\nDashboard, API and artifacts"),
    ]

    for left, top, right, bottom, color, heading, body in boxes:
        draw.rounded_rectangle((left, top, right, bottom), radius=24, fill=color, outline="#9FB3C8", width=4)
        draw_centered_multiline(draw, (left + 15, top + 20, right - 15, top + 90), heading, stage_font, "#17365D")
        draw_centered_multiline(draw, (left + 20, top + 88, right - 20, bottom - 20), body, body_font, "#243B53")

    def arrow(start, end):
        draw.line((start, end), fill="#1F4E79", width=10)
        ex, ey = end
        sx, sy = start
        if abs(ex - sx) >= abs(ey - sy):
            direction = 1 if ex > sx else -1
            points = [(ex, ey), (ex - 28 * direction, ey - 18), (ex - 28 * direction, ey + 18)]
        else:
            direction = 1 if ey > sy else -1
            points = [(ex, ey), (ex - 18, ey - 28 * direction), (ex + 18, ey - 28 * direction)]
        draw.polygon(points, fill="#1F4E79")

    arrow((390, 325), (465, 325))
    arrow((775, 325), (850, 325))
    arrow((1160, 325), (1235, 325))
    arrow((1390, 430), (1390, 520))
    arrow((1235, 520), (600, 680))
    arrow((600, 700), (735, 700))
    arrow((1065, 700), (1200, 700))

    draw.rounded_rectangle((210, 900, 1590, 995), radius=18, fill="#17365D")
    draw_centered_multiline(
        draw,
        (230, 908, 1570, 988),
        "Research boundary: non-diagnostic, anonymized, human-reviewed, and evaluated only on labelled benchmark data",
        small_font,
        "#FFFFFF",
        spacing=4,
    )
    canvas.save(path, quality=95)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build the Review 3 project report.")
    parser.add_argument(
        "--source",
        type=Path,
        default=DEFAULT_SOURCE,
        help="Path to the Review 3 Word template.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Path where the filled report should be written.",
    )
    parser.add_argument(
        "--diagram",
        type=Path,
        default=DEFAULT_DIAGRAM,
        help="Temporary path for the generated architecture diagram.",
    )
    return parser.parse_args()


def build_report(source: Path, output: Path, diagram: Path) -> None:
    if not source.exists():
        raise FileNotFoundError(
            f"Template not found: {source}. Pass --source /path/to/template.docx."
        )

    doc = Document(source)
    remove_template_content(doc)
    configure_styles(doc)
    diagram.parent.mkdir(parents=True, exist_ok=True)
    create_architecture_diagram(diagram)

    cover_section = doc.sections[0]
    intro_section = doc.add_section(WD_SECTION.NEW_PAGE)
    copy_page_geometry(cover_section, intro_section)

    add_heading(doc, "1. Introduction", 1)
    add_body(
        doc,
        "Online communities have become important spaces where people discuss stress, anxiety, "
        "depression, loneliness, burnout, and other difficult experiences. These discussions provide "
        "large volumes of naturally occurring text that can support research on mental-health-related "
        "language. At the same time, social-media text is informal, context-dependent, and ethically "
        "sensitive; therefore, automated outputs must be treated as research signals rather than as "
        "clinical diagnoses."
    )
    add_body(
        doc,
        "Recent work demonstrates that domain-adapted language models, user-level neural models, and "
        "instruction-tuned systems can improve mental-health classification and explanation [1], [4], "
        "[6]. However, many systems stop after predicting a label for an isolated post. They do not show "
        "where a user is situated within a broader online community, whether the user participates across "
        "multiple mental-health contexts, or whether the user acts as a bridge between otherwise separate "
        "groups. Cognitive-network research also shows that community-level language contains mixed and "
        "structurally meaningful emotional patterns [3]."
    )
    add_body(
        doc,
        "This project, titled Mental Health Risk Detection and Social Influence Analysis Platform, "
        "addresses that gap by combining web content mining with social network analysis. The implemented "
        "prototype first benchmarks stress detection on the labelled Dreaddit dataset using a majority "
        "baseline, Multinomial Naive Bayes, Logistic Regression, Linear SVM, and a hybrid text-plus-social-"
        "context model. It then applies an interpretable text model to a separate Reddit mental-health "
        "corpus, aggregates comment-level signals into anonymized user profiles, constructs a weighted "
        "user-community affiliation graph, and computes PageRank, HITS, betweenness, community span, and "
        "participation entropy."
    )
    add_body(
        doc,
        "The main contribution is the transition from isolated stress prediction to explainable community "
        "risk intelligence. The system reports model performance, influential terms, threshold trade-offs, "
        "error cases, community-level signal distributions, cross-community overlap, and bridge users. A "
        "project-specific Bridge-Risk Index combines exploratory stress probability with normalized "
        "betweenness, community span, and participation entropy to prioritize socially important cases for "
        "research inspection. The index is explicitly exploratory and is not a medical score."
    )
    add_body(
        doc,
        "The final output is a faculty-facing Streamlit dashboard supported by reproducible CSV/JSON "
        "artifacts and a lightweight FastAPI interface. It enables a reviewer to compare models, inspect "
        "anonymized users and communities, understand why a text received a particular score, and examine "
        "how users connect across communities. All raw usernames are converted into one-way salted hashes, "
        "and stress estimates transferred to the graph corpus are clearly separated from validated "
        "held-out benchmark results."
    )
    add_callout(
        doc,
        "Ethical scope",
        "The prototype is intended only for academic analysis and demonstration. It must not be used for "
        "diagnosis, automated intervention, identity discovery, or crisis decisions. Any outreach scenario "
        "requires human review, consent, and moderator- or recipient-approved communication channels.",
    )

    literature_section = doc.add_section(WD_SECTION.NEW_PAGE)
    copy_page_geometry(cover_section, literature_section)
    set_landscape(literature_section)
    add_heading(doc, "2. Literature Review Summary Table", 1)
    add_body(
        doc,
        "The following studies were selected because they represent recent work after 2020 on domain-"
        "specific language models, multitask symptom detection, user-level classification, interpretable "
        "mental-health analysis, stress detection, and network-based analysis of Reddit communities. "
        "Together, they reveal a gap for one reproducible system that combines validated text modelling, "
        "interpretable evidence, anonymized user aggregation, community overlap, and bridge-user analysis."
    )
    literature_headers = [
        "Authors and Year\n(Reference)",
        "Title\n(Study)",
        "Concept / Framework",
        "Methodology / Implementation",
        "Dataset Details / Analysis",
        "Relevant Finding",
        "Limitations / Research Gap",
    ]
    literature_rows = [
        [
            "Ji et al., 2022 [1]",
            "MentalBERT: Publicly Available Pretrained Language Models for Mental Healthcare",
            "Domain-adaptive pretraining for mental-health NLP",
            "Trained MentalBERT and MentalRoBERTa masked-language models and evaluated them on downstream mental-disorder detection benchmarks.",
            "Mental-health social-media corpora and multiple benchmark tasks.",
            "Target-domain pretraining improved mental-health detection compared with general-purpose pretrained representations.",
            "Focuses on text classification; does not model user-community structure, influence, or bridge roles.",
        ],
        [
            "Lokala et al., 2022 [2]",
            "A Computational Approach to Understand Mental Health from Reddit",
            "Knowledge-aware multitask learning (GeM)",
            "Knowledge-assisted RoBERTa bi-encoder jointly predicts mental-health symptoms and gender-related language.",
            "Approximately 150,000 Reddit posts/comments; four symptom labels and two gender labels in a cardiovascular-disease context.",
            "Improved recall by 2.14% for symptom identification and 2.55% for gender identification.",
            "Disease- and gender-specific setting; no social-network or community-influence analysis.",
        ],
        [
            "Joseph et al., 2021 [3]",
            "Cognitive Network Science Quantifies Feelings Expressed in Suicide Letters and Reddit Mental Health Communities",
            "Cognitive network science with affective enrichment",
            "Constructed syntactic/semantic co-occurrence networks, detected semantic communities, and compared emotion and topic structures.",
            "142 suicide notes and about 77,000 posts from anxiety, depression, schizophrenia, and DIY Reddit communities.",
            "Identified sadness, fear, trust, and mixed positive-negative framing as community-specific structural patterns.",
            "Primarily aggregate semantic analysis; no predictive user-level risk model or influence ranking.",
        ],
        [
            "Chen et al., 2023 [4]",
            "Detecting Reddit Users with Depression Using a Hybrid Neural Network SBERT-CNN",
            "User-level semantic and temporal modelling",
            "Sentence-BERT encodes post semantics and a CNN captures cross-post behavioural patterns for each user.",
            "Self-reported Mental Health Diagnoses (SMHD) Reddit user histories.",
            "Reported 0.86 accuracy and 0.86 F1 for depression-user detection.",
            "Depression-specific; limited community explanation and no explicit graph-based social-context layer.",
        ],
        [
            "Oryngozha et al., 2023 [5]",
            "Detection and Analysis of Stress-Related Posts in Reddit Academic Communities",
            "Classical supervised stress detection and cross-domain analysis",
            "Compared text features and classifiers; Bag of Words with Logistic Regression was the strongest reported combination.",
            "Dreaddit for training/evaluation plus human-annotated academic-subreddit posts.",
            "Reported F1 of 0.79 on Dreaddit and 72% accuracy on the human-annotated academic sample.",
            "Domain transfer remains difficult; analysis is predominantly text-based and lacks user-network influence measures.",
        ],
        [
            "Yang et al., 2024 [6]",
            "MentaLLaMA: Interpretable Mental Health Analysis on Social Media with Large Language Models",
            "Instruction-tuned, interpretable mental-health LLM",
            "Built the IMHI instruction dataset and fine-tuned LLaMA2 models for prediction plus natural-language explanation.",
            "105,000 samples from 10 sources, covering eight tasks and ten evaluation sets.",
            "Approached discriminative-model performance while producing high-quality explanations.",
            "Higher computational cost and explanation-validation burden; no explicit network or bridge-user analysis.",
        ],
    ]
    add_table(
        doc,
        literature_headers,
        literature_rows,
        [0.9, 1.25, 1.3, 1.55, 1.45, 1.4, 1.65],
        font_size=7.4,
        header_size=7.5,
    )
    content_section = doc.add_section(WD_SECTION.NEW_PAGE)
    set_portrait(content_section, cover_section)

    add_heading(doc, "3. Objective of the Project", 1)
    add_body(
        doc,
        "The overall objective is to design and evaluate an explainable web-mining platform that detects "
        "stress-related language in Reddit text and connects these content signals with community and "
        "social-position information."
    )
    objectives = [
        "To prepare and normalize public Reddit datasets while removing unusable records and anonymizing all user identifiers.",
        "To benchmark multiple text-classification approaches on the fixed Dreaddit train/test split using accuracy, precision, recall, F1, and ROC-AUC.",
        "To explain model behaviour through influential terms, feature differences, threshold analysis, confusion matrices, and false-positive/false-negative inspection.",
        "To apply the selected interpretable model to a large mental-health Reddit corpus and aggregate comment-level signals into user-level profiles.",
        "To construct a user-community affiliation network and measure PageRank, HITS hub/authority scores, betweenness, community span, participation entropy, and overlap.",
        "To identify high-signal communities and cross-community bridge users through an exploratory Bridge-Risk Index.",
        "To present the complete methodology and evidence through a reproducible Streamlit dashboard, downloadable artifacts, and a lightweight FastAPI endpoint.",
    ]
    objective_num_id = create_numbering_definition(doc, bullet=False)
    for objective in objectives:
        add_numbered(doc, objective, num_id=objective_num_id)

    add_heading(doc, "Unique Features of the Project", 2)
    unique_features = [
        "Clear separation between validated benchmark performance and exploratory transfer estimates on the network corpus.",
        "A combined content-and-network view that answers who, why, where, and how users connect across communities.",
        "A project-specific Bridge-Risk Index that joins stress-language signals with graph position without presenting the result as a diagnosis.",
        "Faculty-oriented explainability panels, case studies, and downloadable artifacts rather than only a prediction screen.",
        "Privacy-by-design through deterministic salted hashing and explicit prohibition of identity resolution or automatic outreach.",
    ]
    for feature in unique_features:
        add_bullet(doc, feature)

    add_heading(doc, "4. Work Done and Implementation", 1)
    add_heading(doc, "a. Methodology Adapted", 2)
    doc.add_picture(str(diagram), width=Inches(6.2))
    caption = doc.add_paragraph(style="Report Caption")
    caption.add_run("Figure 1. End-to-end architecture of the implemented research prototype.")

    methodology_steps = [
        "Dataset ingestion: Load the fixed Dreaddit train/test files and the public Reddit mental-health graph corpus. Required fields are checked before analysis.",
        "Text preparation: Fill missing text, remove URLs and excess whitespace, normalize content, discard deleted/empty records, and generate deterministic salted identifiers for users.",
        "Model benchmarking: Compare a majority baseline, TF-IDF with Multinomial Naive Bayes, TF-IDF with Logistic Regression, TF-IDF with Linear SVM, and a hybrid Logistic Regression model that combines text with social-context features.",
        "Model selection and explanation: Retain the hybrid model as the strongest held-out benchmark result. Use the text Logistic Regression model for transparent coefficient-based term explanations and transfer scoring on the graph corpus.",
        "Signal enrichment: Compute stress probability, binary stress class, sentiment, dominant emotion, and language indicators such as anxiety, depression, loneliness, burnout, and social isolation.",
        "User aggregation and graph construction: Group comments by anonymized user and connect each user to the mental-health communities in which the user participates, producing a weighted bipartite affiliation graph.",
        "Network analytics: Calculate PageRank, HITS, approximate betweenness, community span, participation entropy, cross-community overlap, and the exploratory Bridge-Risk Index.",
        "Reporting and interaction: Save reproducible CSV/JSON outputs, expose a lightweight FastAPI run interface, and display validation, explainability, network analysis, user profiles, uploads, and case studies through Streamlit.",
    ]
    methodology_num_id = create_numbering_definition(doc, bullet=False)
    for step in methodology_steps:
        add_numbered(doc, step, num_id=methodology_num_id)
    add_callout(
        doc,
        "Validity rule",
        "Only the Dreaddit held-out split is used for formal classification metrics. Stress probabilities "
        "on the separate graph corpus are transfer estimates and are interpreted as exploratory language "
        "signals, not ground-truth mental-health labels.",
    )

    add_heading(doc, "b. Dataset Used", 2)
    dataset_rows = [
        [
            "Dreaddit labelled stress dataset [7]",
            "3,553 labelled Reddit segments from 10 subreddits",
            "Binary stress / non-stress",
            "Model training, held-out comparison, threshold and error analysis",
        ],
        [
            "Reddit Mental Health Disorder Graph corpus [8]",
            "99,147 comments from 8,034 users across six communities",
            "Community membership; no stress ground truth",
            "Exploratory transfer scoring, user aggregation, community and influence analysis",
        ],
    ]
    add_table(
        doc,
        ["Dataset", "Scale", "Labels / Structure", "Use in This Project"],
        dataset_rows,
        [1.55, 1.55, 1.35, 1.75],
        font_size=9,
        header_size=8.5,
        first_col_bold=True,
    )

    add_heading(doc, "Dataset Preparation", 3)
    for item in [
        "Missing text is replaced with an empty value before normalization; URLs and repeated whitespace are removed.",
        "Deleted, removed, or empty records are excluded from usable analysis.",
        "Usernames are normalized and converted into salted SHA-256 identifiers; raw identities are not displayed in results.",
        "Dreaddit social-context fields such as karma, upvote ratio, number of comments, sentiment, and readability are standardized for the hybrid model.",
        "For the network corpus, comments are aggregated by anonymized user and subreddit to construct weighted user-community affiliations.",
    ]:
        add_bullet(doc, item)

    add_heading(doc, "Train-Test Split", 3)
    add_body(
        doc,
        "The official fixed Dreaddit split was retained to avoid leakage and to make the experiment "
        "reproducible. The training set contains 2,838 rows: 1,350 non-stress and 1,488 stress examples. "
        "The test set contains 715 rows: 346 non-stress and 369 stress examples. Overall, the positive "
        "stress rate is 52.27%, giving a near-balanced benchmark. The separate 99,147-comment graph corpus "
        "is not included in this supervised split because it does not contain compatible ground-truth "
        "stress labels."
    )

    doc.add_page_break()
    add_heading(doc, "c. Module-Wise Description", 2)
    module_rows = [
        [
            "Data ingestion and preprocessing",
            "Implemented",
            "Loads CSV snapshots, validates fields, cleans text, removes unusable records, and anonymizes users.",
        ],
        [
            "Benchmark modelling",
            "Implemented",
            "Trains and compares five models on the fixed Dreaddit split and saves held-out metrics.",
        ],
        [
            "Explainability and error analysis",
            "Implemented",
            "Produces influential terms, threshold trade-offs, feature-lift analysis, confusion matrix, and error labels.",
        ],
        [
            "Signal enrichment",
            "Implemented",
            "Adds stress probability, sentiment, dominant emotion, and mental-health-related language indicators.",
        ],
        [
            "Network and community analytics",
            "Implemented",
            "Builds the user-community affiliation graph and computes overlap, PageRank, HITS, betweenness, and entropy.",
        ],
        [
            "Bridge-Risk and case studies",
            "Implemented",
            "Ranks cross-community bridge users and generates anonymized user, community, and bridge evidence.",
        ],
        [
            "Dashboard and API",
            "Prototype implemented",
            "Streamlit research console, flexible CSV upload, live text analysis, and FastAPI /health and /runs endpoints.",
        ],
    ]
    add_table(
        doc,
        ["Module", "Status", "Implementation / Output"],
        module_rows,
        [1.55, 1.15, 3.5],
        font_size=9,
        header_size=8.5,
        first_col_bold=True,
    )

    add_heading(doc, "d. Tools Used", 2)
    tool_rows = [
        ["Programming language", "Python 3.11+", "Core research pipeline and application logic"],
        ["Data processing", "pandas, NumPy", "Dataset loading, transformation, aggregation, and artifact generation"],
        ["Machine learning", "scikit-learn, joblib", "TF-IDF, Naive Bayes, Logistic Regression, Linear SVM, metrics, and model persistence"],
        ["Network analysis", "NetworkX", "Affiliation graph construction, PageRank, HITS, betweenness, and graph summaries"],
        ["Dashboard and charts", "Streamlit, Altair", "Interactive faculty-facing interface and analytical visualizations"],
        ["API", "FastAPI, Pydantic, Uvicorn", "Health check and pipeline-run interface"],
        ["Testing", "Python unittest", "Preprocessing, dataset-adapter, pipeline-output, and outreach-safety tests"],
        ["Storage", "CSV, JSON, Joblib artifacts", "Reproducible offline experiment outputs; database persistence is a future extension"],
    ]
    add_table(
        doc,
        ["Category", "Tools / Libraries", "Purpose"],
        tool_rows,
        [1.45, 1.9, 2.85],
        font_size=9,
        header_size=8.5,
        first_col_bold=True,
    )

    reserved_section = doc.add_section(WD_SECTION.NEW_PAGE)
    set_portrait(reserved_section, cover_section)
    add_heading(doc, "e. Screenshot and Demo along with Visualization", 2)
    for _ in range(8):
        doc.add_paragraph(style="Report Body")

    results_section = doc.add_section(WD_SECTION.NEW_PAGE)
    set_portrait(results_section, cover_section)
    add_heading(doc, "6. Results and Discussion", 1)
    add_heading(doc, "6.1 Held-Out Model Evaluation", 2)
    model_rows = [
        ["Hybrid text + social context", "0.7566", "0.7481", "0.7967", "0.7717", "0.8255"],
        ["TF-IDF + Naive Bayes", "0.6839", "0.6372", "0.8997", "0.7461", "0.8139"],
        ["TF-IDF + Logistic Regression", "0.7105", "0.7025", "0.7615", "0.7308", "0.8070"],
        ["TF-IDF + Linear SVM", "0.7091", "0.7028", "0.7561", "0.7285", "0.7936"],
        ["Majority baseline", "0.5161", "0.5161", "1.0000", "0.6808", "0.5000"],
    ]
    add_table(
        doc,
        ["Model", "Accuracy", "Precision", "Recall", "F1", "ROC-AUC"],
        model_rows,
        [2.15, 0.78, 0.82, 0.72, 0.65, 0.88],
        font_size=8.7,
        header_size=8.2,
        first_col_bold=True,
    )
    add_body(
        doc,
        "The hybrid text-plus-social-context model obtained the strongest held-out result with F1 = "
        "0.7717 and ROC-AUC = 0.8255. It improved F1 by 0.0409 over the interpretable text Logistic "
        "Regression model. The Naive Bayes model achieved the highest recall (0.8997) but lower precision, "
        "showing that it captured more stressed examples at the cost of more false alarms. The majority "
        "baseline produced a superficially high positive-class F1 because it predicted every example as "
        "stress; its 0.5000 ROC-AUC confirms that it had no ranking ability."
    )
    add_body(
        doc,
        "The best F1 is close to, but does not yet exceed, the initial project target of 0.78; the shortfall "
        "is 0.0083. This provides a clear next step for transformer comparison, hyperparameter tuning, and "
        "probability calibration. For explainability and graph-corpus transfer, the text Logistic Regression "
        "model was retained because its coefficients allow direct term-level interpretation. On the 715-row "
        "test set it produced 227 true negatives, 281 true positives, 119 false positives, and 88 false "
        "negatives."
    )

    add_heading(doc, "6.2 Network and Community Analysis", 2)
    network_rows = [
        ["Comments analysed", "99,147", "Large-scale exploratory mental-health community corpus"],
        ["Anonymized users", "8,034", "User profiles generated without displaying raw usernames"],
        ["Communities", "6", "Anxiety, depression, OCD, ADHD, eating disorders, and gaming control"],
        ["User-community edges", "12,135", "Weighted affiliation links based on community participation"],
        ["Cross-community users", "3,787 (47.14%)", "Nearly half of users participate in more than one community"],
        ["Highest exploratory community signal", "Anxiety", "Average stress probability 0.5022; predicted high-signal rate 11.38%"],
        ["Top bridge example", "4 communities", "Normalized betweenness 0.9877 and Bridge-Risk Index 0.5315"],
    ]
    add_table(
        doc,
        ["Measure", "Result", "Interpretation"],
        network_rows,
        [1.75, 1.35, 3.1],
        font_size=9,
        header_size=8.5,
        first_col_bold=True,
    )
    add_body(
        doc,
        "The network analysis shows why a content-only classifier is insufficient for this project. "
        "A total of 47.14% of users participated across multiple communities, creating meaningful bridge "
        "positions that cannot be observed from one post at a time. PageRank and HITS describe visibility "
        "and hub-authority patterns, while betweenness and participation entropy identify users who connect "
        "otherwise separate community contexts. The Bridge-Risk Index combines these structural features "
        "with language signals to support case-study prioritization."
    )
    add_body(
        doc,
        "The anxiety community showed the highest transferred average stress probability (0.5022), the "
        "highest predicted high-signal rate (11.38%), and the most negative average sentiment (-0.2283) "
        "among the six communities. These values must not be interpreted as prevalence estimates because "
        "the graph corpus has no compatible stress ground truth and the text model was trained on Dreaddit. "
        "They are useful only for comparing exploratory language patterns within this dataset."
    )

    add_heading(doc, "6.3 Limitations and Future Work", 2)
    limitations = [
        "The system detects stress-related language and is not a diagnostic or clinical decision-making tool.",
        "Stress probabilities on the network corpus may be affected by domain shift and are not validated against ground-truth labels.",
        "The implemented large-scale network is a user-community affiliation graph; it captures shared participation rather than direct replies or friendship.",
        "The present analysis is mostly cross-sectional because complete temporal interaction histories are unavailable.",
        "The current best benchmark model remains slightly below the initial 0.78 F1 target.",
    ]
    for limitation in limitations:
        add_bullet(doc, limitation)
    add_body(
        doc,
        "Future work will compare a domain-specific transformer on the same fixed split, improve calibration "
        "and subgroup testing, add temporal trajectories when timestamps are complete, evaluate bridge "
        "rankings with manual expert review, and introduce SQL persistence and expanded run-history APIs. "
        "Any future outreach component must remain consent-based, human-reviewed, and non-diagnostic."
    )

    references_section = doc.add_section(WD_SECTION.NEW_PAGE)
    set_portrait(references_section, cover_section)
    add_heading(doc, "7. References - IEEE Standard", 1)
    references = [
        '[1] S. Ji, T. Zhang, L. Ansari, J. Fu, P. Tiwari, and E. Cambria, "MentalBERT: Publicly Available Pretrained Language Models for Mental Healthcare," in Proc. Language Resources and Evaluation Conf. (LREC), 2022. [Online]. Available: https://arxiv.org/abs/2110.15621',
        '[2] U. Lokala et al., "A Computational Approach to Understand Mental Health from Reddit: Knowledge-Aware Multitask Learning Framework," arXiv:2203.11856, 2022, doi: 10.48550/arXiv.2203.11856.',
        '[3] S. M. Joseph, S. Citraro, V. Morini, G. Rossetti, and M. Stella, "Cognitive Network Science Quantifies Feelings Expressed in Suicide Letters and Reddit Mental Health Communities," arXiv:2110.15269, 2021.',
        '[4] Z. Chen, R. Yang, S. Fu, N. Zong, H. Liu, and M. Huang, "Detecting Reddit Users with Depression Using a Hybrid Neural Network SBERT-CNN," in 2023 IEEE 11th Int. Conf. Healthcare Informatics (ICHI), 2023, doi: 10.1109/ICHI57859.2023.00035.',
        '[5] N. Oryngozha, P. Shamoi, and A. Igali, "Detection and Analysis of Stress-Related Posts in Reddit Academic Communities," arXiv:2312.01050, 2023.',
        '[6] K. Yang, T. Zhang, Z. Kuang, Q. Xie, J. Huang, and S. Ananiadou, "MentaLLaMA: Interpretable Mental Health Analysis on Social Media with Large Language Models," in Proc. ACM Web Conf. (WWW), 2024, doi: 10.1145/3589334.3648137.',
        '[7] E. Turcan and K. McKeown, "Dreaddit: A Reddit Dataset for Stress Analysis in Social Media," in Proc. 10th Int. Workshop Health Text Mining and Information Analysis, Hong Kong, 2019, pp. 97-107, doi: 10.18653/v1/D19-6213.',
        '[8] lewisc4, "Mental Health Disorder Classification Using Graph-Based Machine Learning," GitHub repository, 2023. [Online]. Available: https://github.com/lewisc4/Mental-Health-Disorder-Classifier. Accessed: Jun. 25, 2026.',
    ]
    for reference in references:
        paragraph = doc.add_paragraph(style="Report Body")
        paragraph.paragraph_format.left_indent = Inches(0.25)
        paragraph.paragraph_format.first_line_indent = Inches(-0.25)
        paragraph.paragraph_format.space_after = Pt(6)
        run = paragraph.add_run(reference)
        set_run_font(run, size=10)

    doc.core_properties.title = "Mental Health Risk Detection and Social Influence Analysis Platform - Review 3"
    doc.core_properties.subject = "Web Mining and Social Network Analysis project report"
    doc.core_properties.keywords = "mental health, stress detection, Reddit, web mining, social network analysis"
    output.parent.mkdir(parents=True, exist_ok=True)
    doc.save(output)
    print(output)


if __name__ == "__main__":
    cli_args = parse_args()
    build_report(cli_args.source, cli_args.output, cli_args.diagram)
