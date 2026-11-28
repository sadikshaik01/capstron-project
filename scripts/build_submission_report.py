"""Build the concise, evidence-gated KLEF capstone submission report.

This generator intentionally starts from the supplied KLEF Cluster A template,
preserves its cover design, and writes a new report beside (not over) the
legacy reports.  It is deliberately conservative about claims: historical
Bank Marketing experiments are labelled exploratory and the current formal
acceptance outcome is NON_PASS.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable, Sequence

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = Path(
    r"C:\Users\SHAIK SADIK\Downloads\KL_BTech_Capstone_Final_Report_Cluster_A_Software_Systems_Engineering.docx"
)
OUT_DIR = ROOT / "reports"
ASSET_DIR = OUT_DIR / "KLCAP-2026-00160_Submission_Report_assets"
OUTPUT = OUT_DIR / "KLCAP-2026-00160_Submission_Report.docx"
ACCEPTANCE = ROOT / "results" / "acceptance" / "acceptance_report_current.json"

TITLE = "Budget-Aware AutoML Orchestrator with Multi-Fidelity Search and Carbon-Normalised Model Selection"
SHORT_TITLE = "Budget-Aware AutoML Orchestrator"
TEAM = [
    ("Shaik Sadik", "2300032075"),
    ("K Abhiram", "2300030343"),
    ("Sri Vardhini", "2300032290"),
]
BLUE = "17365D"
MID_BLUE = "1F4E79"
PALE_BLUE = "D9EAF7"
PALE_GREEN = "E2F0D9"
PALE_RED = "FCE4D6"
GRAY = "F2F2F2"


def set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell_margins(cell, top=80, start=100, bottom=80, end=100) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for edge, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{edge}"))
        if node is None:
            node = OxmlElement(f"w:{edge}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_table_borders(table, color: str = "A6A6A6", size: str = "4") -> None:
    tbl_pr = table._tbl.tblPr
    borders = tbl_pr.first_child_found_in("w:tblBorders")
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        tbl_pr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        tag = qn(f"w:{edge}")
        node = borders.find(tag)
        if node is None:
            node = OxmlElement(f"w:{edge}")
            borders.append(node)
        node.set(qn("w:val"), "single")
        node.set(qn("w:sz"), size)
        node.set(qn("w:space"), "0")
        node.set(qn("w:color"), color)


def set_repeat_table_header(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    repeat = OxmlElement("w:tblHeader")
    repeat.set(qn("w:val"), "true")
    tr_pr.append(repeat)


def prevent_row_break(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    cant_split = OxmlElement("w:cantSplit")
    tr_pr.append(cant_split)


def set_cell_text(cell, text: str, *, bold: bool = False, size: float = 9.0, color: str = "000000") -> None:
    cell.text = ""
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    run = p.add_run(str(text))
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = RGBColor.from_string(color)
    set_cell_margins(cell)


def replace_para(paragraph, text: str, *, size: float | None = None, bold: bool | None = None) -> None:
    paragraph.clear()
    run = paragraph.add_run(text)
    run.font.name = "Times New Roman"
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold


def add_field(paragraph, instruction: str) -> None:
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = instruction
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = "1"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.extend((begin, instr, separate, text, end))


def set_page_numbering(section, fmt: str, start: int = 1) -> None:
    sect_pr = section._sectPr
    pg_num = sect_pr.find(qn("w:pgNumType"))
    if pg_num is None:
        pg_num = OxmlElement("w:pgNumType")
        sect_pr.append(pg_num)
    pg_num.set(qn("w:fmt"), fmt)
    pg_num.set(qn("w:start"), str(start))


def set_page_geometry(section) -> None:
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(3.8)
    section.right_margin = Cm(2.5)
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.header_distance = Cm(1.25)
    section.footer_distance = Cm(1.25)


def add_footer_page_number(section) -> None:
    section.footer.is_linked_to_previous = False
    p = section.footer.paragraphs[0]
    p.clear()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.paragraph_format.space_after = Pt(0)
    run = p.add_run()
    run.font.name = "Times New Roman"
    run.font.size = Pt(10)
    add_field(p, " PAGE ")


def set_doc_defaults(doc: Document) -> None:
    styles = doc.styles
    # Do not edit Normal or the built-in heading styles. The university cover
    # uses those styles, and changing them changes the supplied cover layout.
    def report_style(name: str, size: float, *, bold: bool = False, color: str = "000000", line_spacing: float = 1.5):
        if name not in styles:
            style = styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        else:
            style = styles[name]
        style.font.name = "Times New Roman"
        style.font.size = Pt(size)
        style.font.bold = bold
        style.font.color.rgb = RGBColor.from_string(color)
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
        style.paragraph_format.line_spacing = line_spacing
        return style

    body = report_style("Report Body", 12)
    body.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    body.paragraph_format.space_before = Pt(0)
    body.paragraph_format.space_after = Pt(6)

    chapter = report_style("Report Chapter", 16, bold=True, color=BLUE)
    chapter.paragraph_format.space_before = Pt(12)
    chapter.paragraph_format.space_after = Pt(6)
    chapter.paragraph_format.keep_with_next = True

    section = report_style("Report Section", 14, bold=True, color=BLUE)
    section.paragraph_format.space_before = Pt(12)
    section.paragraph_format.space_after = Pt(6)
    section.paragraph_format.keep_with_next = True

    subsection = report_style("Report Subsection", 12, bold=True)
    subsection.paragraph_format.space_before = Pt(8)
    subsection.paragraph_format.space_after = Pt(4)
    subsection.paragraph_format.keep_with_next = True

    if "Report Caption" not in styles:
        caption = styles.add_style("Report Caption", WD_STYLE_TYPE.PARAGRAPH)
        caption.font.name = "Times New Roman"
        caption.font.size = Pt(10)
        caption.font.bold = False
        caption.paragraph_format.space_before = Pt(4)
        caption.paragraph_format.space_after = Pt(8)

    if "Front Matter" not in styles:
        front = styles.add_style("Front Matter", WD_STYLE_TYPE.PARAGRAPH)
        front.font.name = "Times New Roman"
        front.font.size = Pt(12)
        front.paragraph_format.line_spacing = 1.5
        front.paragraph_format.space_after = Pt(6)

    if "Report Bullet" not in styles:
        bullet = styles.add_style("Report Bullet", WD_STYLE_TYPE.PARAGRAPH)
        bullet.font.name = "Times New Roman"
        bullet.font.size = Pt(11)
        bullet.paragraph_format.left_indent = Inches(0.28)
        bullet.paragraph_format.first_line_indent = Inches(-0.18)
        bullet.paragraph_format.line_spacing = 1.25
        bullet.paragraph_format.space_after = Pt(3)

    settings = doc.settings.element
    update_fields = settings.find(qn("w:updateFields"))
    if update_fields is None:
        update_fields = OxmlElement("w:updateFields")
        settings.append(update_fields)
    update_fields.set(qn("w:val"), "true")


def add_centered(doc: Document, text: str, *, size: float = 12, bold: bool = False, after: float = 6, before: float = 0) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(after)
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(size)
    r.font.bold = bold


def add_front_title(doc: Document, text: str) -> None:
    add_centered(doc, text.upper(), size=14, bold=True, after=18, before=18)


def add_p(doc: Document, text: str, *, style: str | None = None, center: bool = False, italic: bool = False) -> None:
    p = doc.add_paragraph(style=style or "Report Body")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(12)
    r.font.italic = italic


def add_bullets(doc: Document, items: Iterable[str]) -> None:
    for item in items:
        p = doc.add_paragraph(style="Report Bullet")
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.25
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run("• " + item)
        r.font.name = "Times New Roman"
        r.font.size = Pt(11)


def add_chapter(doc: Document, number: int, title: str) -> None:
    doc.add_page_break()
    p = doc.add_paragraph(style="Report Chapter")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(16)
    p.paragraph_format.keep_with_next = True
    p.clear()
    run = p.add_run(f"CHAPTER {number}\n{title.upper()}")
    run.font.name = "Times New Roman"
    run.font.size = Pt(16)
    run.font.bold = True
    run.font.color.rgb = RGBColor.from_string(BLUE)


def add_section(doc: Document, label: str, title: str) -> None:
    p = doc.add_paragraph(style="Report Section")
    p.paragraph_format.keep_with_next = True
    p.clear()
    r = p.add_run(f"{label} {title}")
    r.font.name = "Times New Roman"
    r.font.size = Pt(14)
    r.font.bold = True
    r.font.color.rgb = RGBColor.from_string(BLUE)


def add_subsection(doc: Document, label: str, title: str) -> None:
    p = doc.add_paragraph(style="Report Subsection")
    p.paragraph_format.keep_with_next = True
    p.clear()
    r = p.add_run(f"{label} {title}")
    r.font.name = "Times New Roman"
    r.font.size = Pt(12)
    r.font.bold = True


def add_table(doc: Document, caption: str, headers: Sequence[str], rows: Sequence[Sequence[str]], widths: Sequence[float] | None = None) -> None:
    cap = doc.add_paragraph(style="Report Caption")
    cap.paragraph_format.keep_with_next = True
    cap.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = cap.add_run(caption)
    r.font.name = "Times New Roman"
    r.font.size = Pt(10)
    r.font.bold = True
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_table_borders(table)
    header = table.rows[0]
    set_repeat_table_header(header)
    prevent_row_break(header)
    for i, value in enumerate(headers):
        set_cell_shading(header.cells[i], MID_BLUE)
        set_cell_text(header.cells[i], value, bold=True, size=8.5, color="FFFFFF")
        if widths:
            header.cells[i].width = Inches(widths[i])
    for n, row_values in enumerate(rows):
        cells = table.add_row().cells
        prevent_row_break(table.rows[-1])
        fill = "FFFFFF" if n % 2 == 0 else "F7FAFC"
        for i, value in enumerate(row_values):
            set_cell_shading(cells[i], fill)
            set_cell_text(cells[i], value, size=8.5)
            if widths:
                cells[i].width = Inches(widths[i])
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_after = Pt(2)


def add_figure(doc: Document, image: Path, caption: str, number: int, width: float = 5.6) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    r = p.add_run()
    r.add_picture(str(image), width=Inches(width))
    c = doc.add_paragraph(style="Report Caption")
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    c.paragraph_format.space_after = Pt(10)
    run = c.add_run(f"Figure {number}: {caption}")
    run.font.name = "Times New Roman"
    run.font.size = Pt(10)


def draw_box(ax, x, y, w, h, title, lines, face="#EEF4FB", edge="#17365D"):
    box = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.02", linewidth=1.25, edgecolor=edge, facecolor=face)
    ax.add_patch(box)
    ax.text(x + w / 2, y + h - 0.06, title, ha="center", va="top", fontsize=9, fontweight="bold", color="#17365D")
    ax.text(x + w / 2, y + h / 2 - 0.03, "\n".join(lines), ha="center", va="center", fontsize=7.6, color="#1F1F1F", linespacing=1.25)


def arrow(ax, start, end, label=None):
    arr = FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=13, linewidth=1.1, color="#4F81BD")
    ax.add_patch(arr)
    if label:
        ax.text((start[0]+end[0])/2, (start[1]+end[1])/2 + 0.025, label, ha="center", va="center", fontsize=6.8, color="#4F81BD")


def make_assets() -> dict[str, Path]:
    ASSET_DIR.mkdir(parents=True, exist_ok=True)
    assets = {}

    fig, ax = plt.subplots(figsize=(10, 5.8))
    ax.set_xlim(0, 10); ax.set_ylim(0, 6); ax.axis("off")
    draw_box(ax, .3, 3.6, 2.0, 1.45, "Data & validation", ["UCI Bank Marketing", "45,211 records; y target", "duration excluded", "64/16/20 split"])
    draw_box(ax, 3.0, 3.6, 1.9, 1.45, "O2 baseline", ["FLAML AutoML", "reference search", "exploratory evidence"])
    draw_box(ax, 3.0, 1.1, 1.9, 1.6, "O3 orchestrator", ["Custom Successive Halving", "12.5 → 25 → 50 → 100%", "candidate promotion/pruning"])
    draw_box(ax, 5.8, 3.6, 1.8, 1.45, "Evaluation", ["ROC-AUC & calibration", "validation threshold", "slice checks"])
    draw_box(ax, 5.8, 1.1, 1.8, 1.6, "Selection", ["constraints", "Pareto frontier", "knee-point / abstain"])
    draw_box(ax, 8.1, 2.35, 1.55, 1.75, "Operations", ["model bundle", "SQLite records", "HTTP API", "dashboard"])
    arrow(ax, (2.3,4.3),(3,4.3)); arrow(ax, (2.3,3.9),(3,1.95))
    arrow(ax, (4.9,4.3),(5.8,4.3)); arrow(ax, (4.9,1.95),(5.8,1.95))
    arrow(ax, (7.6,4.15),(8.1,3.5)); arrow(ax, (7.6,1.95),(8.1,2.9))
    ax.text(5, .35, "Dashed claim boundary: architecture and component tests are demonstrated; independent comparative acceptance is not yet established.", ha="center", fontsize=7.5, color="#7F6000")
    fig.tight_layout()
    path = ASSET_DIR / "figure_4_1_system_architecture.png"; svg = path.with_suffix(".svg")
    fig.savefig(path, dpi=220, bbox_inches="tight"); fig.savefig(svg, bbox_inches="tight"); plt.close(fig); assets["architecture"] = path

    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.set_xlim(0, 10); ax.set_ylim(0, 5); ax.axis("off")
    rungs = [("Rung 1", "12 candidates\n12.5% train", 1.0), ("Rung 2", "6 retained\n25% train", 3.1), ("Rung 3", "3 retained\n50% train", 5.2), ("Final rung", "3 finalists\n100% train", 7.3)]
    for label, detail, x in rungs:
        draw_box(ax, x, 1.7, 1.55, 1.65, label, detail.split("\n"), face="#EEF4FB")
    for x in (2.55, 4.65, 6.75): arrow(ax, (x,2.5),(x+.55,2.5), "rank + prune")
    ax.text(5, 4.2, "Configured O3 multi-fidelity workflow: eta = 2; lower-ranked candidates are not promoted.", ha="center", fontsize=10, fontweight="bold", color="#17365D")
    ax.text(5, .7, "This diagram describes the configured search mechanics. Counts are from the recorded historical O3 run and are not a formal O2/O3 performance comparison.", ha="center", fontsize=7.7, color="#7F6000")
    fig.tight_layout()
    path = ASSET_DIR / "figure_4_2_multifidelity_workflow.png"; svg = path.with_suffix(".svg")
    fig.savefig(path, dpi=220, bbox_inches="tight"); fig.savefig(svg, bbox_inches="tight"); plt.close(fig); assets["workflow"] = path

    fig, ax = plt.subplots(figsize=(10, 4.8))
    ax.set_xlim(0, 10); ax.set_ylim(0, 6); ax.axis("off")
    statuses = [("AC-1", "INCONCLUSIVE", "component preconditions passed; KPI evidence incomplete", "#FFF2CC"), ("AC-2", "INCONCLUSIVE", "abstention checked; KPI evidence incomplete", "#FFF2CC"), ("AC-3", "INVALID", "no locked independent partition", "#FCE4D6"), ("AC-4", "INCONCLUSIVE", "no matched frozen O2/O3 envelope", "#FFF2CC"), ("NT-1…NT-6", "PASS", "claim, input, fairness and evidence guards", "#E2F0D9"), ("KPI-1…KPI-6", "INCONCLUSIVE", "no valid independent matched evidence", "#FFF2CC")]
    for idx, (code, status, detail, color) in enumerate(statuses):
        col, row = idx % 3, 1 - idx // 3
        x, y = .55 + 3.15*col, 3.25 - 2.45*row
        draw_box(ax, x, y, 2.6, 1.6, f"{code}: {status}", [detail], face=color, edge="#7F6000" if status != "PASS" else "#548235")
    ax.text(5, 5.55, "Current evidence-gated acceptance result: NON_PASS", ha="center", fontsize=12, fontweight="bold", color="#C00000")
    ax.text(5, .45, "Source: results/acceptance/acceptance_report_current.json (generated 27 November 2026 UTC).", ha="center", fontsize=7.5, color="#404040")
    fig.tight_layout()
    path = ASSET_DIR / "figure_6_1_acceptance_status.png"; svg = path.with_suffix(".svg")
    fig.savefig(path, dpi=220, bbox_inches="tight"); fig.savefig(svg, bbox_inches="tight"); plt.close(fig); assets["acceptance"] = path
    return assets


def update_cover(doc: Document) -> None:
    p = doc.paragraphs
    replacements = {
        7: TITLE,
        9: "BACHELOR OF TECHNOLOGY IN COMPUTER SCIENCE AND ENGINEERING",
        11: "SHAIK SADIK (2300032075) | K ABHIRAM (2300030343)",
        12: "SRI VARDHINI (2300032290)",
        14: "Dr. Munish Kumar, [Designation to be confirmed]",
        18: "DEPARTMENT OF COMPUTER SCIENCE AND ENGINEERING",
        20: "Academic Year 2026-27",
        26: TITLE,
        28: "BACHELOR OF TECHNOLOGY IN COMPUTER SCIENCE AND ENGINEERING",
        30: "SHAIK SADIK (2300032075)",
        31: "K ABHIRAM (2300030343)",
        32: "SRI VARDHINI (2300032290)",
        34: "Dr. Munish Kumar, [Designation to be confirmed]",
        39: "DEPARTMENT OF COMPUTER SCIENCE AND ENGINEERING KLEF COLLEGE OF ENGINEERING",
        42: "Academic Year 2026-27",
    }
    for index, text in replacements.items():
        replace_para(p[index], text)
    table = doc.tables[0]
    values = [
        ("Portal project use-case ID", "KLCAP-2026-00160"),
        ("Dominant specialization", "AI for Computational Intelligence"),
        ("Approved project cluster", "Cluster A - Software Systems Engineering"),
        ("Team / group number", "B89"),
        ("Batch and academic year", "2023-27 | 2026-27"),
    ]
    for row, values_row in zip(table.rows[1:], values):
        for cell, value in zip(row.cells, values_row):
            cell.text = value


def add_front_matter(doc: Document) -> None:
    # The supplied template already starts section 3 on a new page after the
    # inner title. Do not add another break here: it would create a blank page.
    add_front_title(doc, "Student Declaration")
    add_p(doc, "We, the undersigned students, declare that this final project report entitled “Budget-Aware AutoML Orchestrator with Multi-Fidelity Search and Carbon-Normalised Model Selection” is a record of work undertaken by us for Project ID KLCAP-2026-00160 during the academic year 2026-27. The report distinguishes implemented components, exploratory experiment observations, and unverified or future work. External datasets, libraries and published sources are acknowledged in the references.")
    add_p(doc, "We understand that institutional approval, guide certification and signatures cannot be represented by this document until they are completed by the authorised persons.")
    add_table(doc, "Table FM.1: Student declaration signatures", ["Student", "University ID", "Signature", "Date"], [[n, i, "________________", "____________"] for n, i in TEAM], [1.6, 1.25, 2.0, 1.1])

    doc.add_page_break()
    add_front_title(doc, "Certificate")
    add_p(doc, "This page is intentionally retained in the university-report format for completion by the authorised guide, Head of Department and any required external examiner. The generated report does not assert certification, approval or a signature that has not been supplied.")
    add_table(doc, "Table FM.2: Authorised certification fields", ["Role", "Name / designation", "Signature", "Date"], [
        ["Faculty guide", "Dr. Munish Kumar, [designation to be confirmed]", "________________", "____________"],
        ["Head of Department", "[To be completed by department]", "________________", "____________"],
        ["External examiner / reviewer", "[If required by the department]", "________________", "____________"],
    ], [1.35, 2.7, 1.25, .8])

    doc.add_page_break()
    add_front_title(doc, "Acknowledgement")
    add_p(doc, "The student team gratefully acknowledges the guidance made available through the Department of Computer Science and Engineering, KLEF College of Engineering. We also acknowledge the maintainers of the UCI Machine Learning Repository, Microsoft FLAML and the open-source Python ecosystem that supported the implementation and reproducibility work reported here. We thank the project reviewers for emphasising traceable evidence, fair comparison envelopes and responsible reporting of limitations.")

    doc.add_page_break()
    add_front_title(doc, "Abstract")
    add_p(doc, "Automated machine learning can shorten the path from tabular data to a usable predictive model, but unbounded search may consume more compute than is acceptable for a student-scale or operational setting. This project implements a budget-aware AutoML prototype for the UCI Bank Marketing benchmark. The reference O2 workflow uses FLAML, while the proposed O3 workflow uses a separately implemented Successive Halving controller to evaluate sampled candidate configurations at progressively larger training-data fidelities. Feasible full-fidelity candidates are then processed by a constrained Pareto selector that can balance ROC-AUC against declared cost metrics. The application includes schema validation, leakage-prone duration-feature exclusion, a deterministic stratified 64/16/20 split, train-only preprocessing, validation-derived decision-threshold analysis, permutation importance, CPU/RAM telemetry, model persistence, SQLite tracking and an HTTP dashboard/API interface.")
    add_p(doc, "The report makes an explicit evidence distinction. The retained local Bank Marketing test partition has been reused during development; therefore recorded O2/O3 values are historical exploratory observations rather than independent final-acceptance evidence. The current acceptance harness reports AC-1 and AC-2 as INCONCLUSIVE, AC-3 as INVALID, AC-4 as INCONCLUSIVE, NT-1 to NT-6 as PASS, and the overall status as NON_PASS. Energy and carbon values, where emitted by O3, are TDP/CPU-utilisation proxy estimates rather than direct electricity measurements. The principal outcome is thus a functioning, testable prototype with an evidence-gated path to future formal validation, not a claim of established comparative superiority.")
    add_p(doc, "Keywords: AutoML; multi-fidelity optimisation; Successive Halving; Pareto selection; Bank Marketing; telemetry; evidence-gated validation.", italic=True)

    doc.add_page_break()
    add_front_title(doc, "Project at a Glance")
    add_table(doc, "Table FM.3: Project identity and current outcome", ["Item", "Verified statement"], [
        ["Project", "KLCAP-2026-00160 — Budget-Aware AutoML Orchestrator with Multi-Fidelity Search and Carbon-Normalised Model Selection"],
        ["Benchmark", "UCI Bank Marketing bundled CSV; 45,211 rows; target y; duration excluded."],
        ["O2 reference", "FLAML AutoML baseline runner, recorded as exploratory evidence unless a valid acceptance envelope is present."],
        ["O3 contribution", "Custom Successive Halving controller with multi-fidelity candidate pruning, constrained Pareto selection and abstention."],
        ["Operational interface", "Python scripts, SQLite experiment records, standard-library ThreadingHTTPServer API and static HTML dashboard."],
        ["Current formal acceptance", "NON_PASS. A locked independent partition and complete matched O2/O3 evidence are still required."],
    ], [1.55, 5.0])

    doc.add_page_break()
    add_front_title(doc, "Team Contribution and Digital-Tool Disclosure")
    add_p(doc, "The following allocation is a working contribution record prepared for review. Each member should verify and amend it before signing; it is not a claim of guide-certified contribution percentages.")
    add_table(doc, "Table FM.4: Working contribution record", ["Member", "University ID", "Indicative contribution areas", "Confirmation"], [
        ["Shaik Sadik", "2300032075", "System integration, data and API/dashboard coordination, report consolidation.", "Pending student confirmation"],
        ["K Abhiram", "2300030343", "Multi-fidelity search, optimisation and experiment-tracking contributions.", "Pending student confirmation"],
        ["Sri Vardhini", "2300032290", "Evaluation, test/acceptance evidence, documentation and result review.", "Pending student confirmation"],
    ], [1.35, 1.25, 3.15, 1.0])
    add_p(doc, "Digital-tool disclosure: automated code and document-assistance tools were used for drafting, formatting and review support. The student team remains responsible for verifying code execution, artefact provenance, citations, factual claims and the final submitted version. No AI-generated output is represented as an unverified experiment result.")

    doc.add_page_break()
    add_front_title(doc, "Table of Contents")
    toc = doc.add_paragraph()
    toc.alignment = WD_ALIGN_PARAGRAPH.LEFT
    toc.paragraph_format.space_after = Pt(8)
    toc_run = toc.add_run("This field is configured to update in Microsoft Word. If page numbers are not shown after opening the DOCX, use Ctrl+A and F9 before submission.")
    toc_run.font.name = "Times New Roman"; toc_run.font.size = Pt(10); toc_run.italic = True
    fld = doc.add_paragraph(style="Front Matter")
    # Use the report-specific heading styles, rather than Word's built-in
    # Heading 1–3, so the cover remains untouched while the TOC can update.
    add_field(fld, ' TOC \\t "Report Chapter,1,Report Section,2,Report Subsection,3" \\h \\z ')
    add_p(doc, "Contents overview: Chapter 1 Project Context; Chapter 2 Literature Review; Chapter 3 Requirements and Acceptance; Chapter 4 Architecture; Chapter 5 Implementation; Chapter 6 Verification; Chapter 7 Results; Chapter 8 Outcomes; Chapter 9 Execution; Chapter 10 Conclusions; References; Appendices.", style="Front Matter")

    doc.add_page_break()
    add_front_title(doc, "List of Figures and Tables")
    add_p(doc, "Figures: Figure 4.1 Overall implemented architecture; Figure 4.2 configured multi-fidelity workflow; Figure 6.1 current evidence-gated acceptance status.", style="Front Matter")
    add_p(doc, "Tables: FM.1–FM.4 front-matter records; Tables 1.1–10.1 chapter evidence; Appendix tables A.1–A.3 evidence and operator summaries.", style="Front Matter")

    doc.add_page_break()
    add_front_title(doc, "Abbreviations")
    add_table(doc, "Table FM.5: Abbreviations used in this report", ["Abbreviation", "Meaning"], [
        ["API", "Application Programming Interface"], ["AutoML", "Automated Machine Learning"], ["ECE", "Expected Calibration Error"], ["FLAML", "Fast and Lightweight AutoML"], ["KPI", "Key Performance Indicator"], ["O2", "Reference AutoML baseline workflow"], ["O3", "Proposed multi-fidelity orchestration workflow"], ["ROC-AUC", "Area under the receiver-operating-characteristic curve"], ["TDP", "Thermal Design Power"], ["UCI", "University of California, Irvine Machine Learning Repository"],
    ], [1.4, 5.0])


def add_chapter_1(doc: Document) -> None:
    add_chapter(doc, 1, "Project Context, Problem Definition and Objectives")
    add_section(doc, "1.1", "Context")
    add_p(doc, "AutoML systems automate choices that otherwise require repeated manual model-family selection, preprocessing coordination and hyperparameter search. For tabular binary classification, the practical value of automation must be balanced against the compute budget consumed while searching. The present project addresses this tension through a prototype that treats search budget, candidate pruning and evidence quality as first-class concerns.")
    add_section(doc, "1.2", "Problem Definition")
    add_p(doc, "A conventional search can allocate similar effort to configurations that are already unpromising. It can also report a high score without documenting whether data partitions were protected, resource boundaries were comparable or energy values were measured. The problem addressed is to build an auditable AutoML orchestration workflow that evaluates candidates at increasing data fidelities, promotes only promising candidates and selects from feasible full-fidelity candidates while retaining operational evidence.")
    add_section(doc, "1.3", "Objectives")
    add_table(doc, "Table 1.1: Project objectives and verifiable outputs", ["ID", "Objective", "Implemented evidence"], [
        ["O1", "Create a leakage-aware tabular data workflow.", "Schema validator; duration exclusion; deterministic stratified split; train-only preprocessing."],
        ["O2", "Provide a reproducible reference AutoML baseline.", "FLAML baseline experiment runner and persisted records."],
        ["O3", "Implement multi-fidelity candidate evaluation and pruning.", "src/optimization/successive_halving.py with configured 12.5%–100% rungs."],
        ["O4", "Support quality/cost-aware final selection.", "Constraint checks, Pareto frontier and knee-point selection; explicit abstention."],
        ["O5", "Expose results through testable operational interfaces.", "Model bundle, SQLite persistence, HTTP endpoints, dashboard and acceptance harness."],
    ], [.55, 2.45, 3.4])
    add_section(doc, "1.4", "Scope and Report Boundary")
    add_p(doc, "The scope is a research-engineering prototype on the Bank Marketing benchmark. It demonstrates data processing, O2/O3 execution mechanics, experiment artefacts, telemetry capture and user-facing prediction. It does not establish cross-domain generalisation, production deployment, direct electrical-energy measurement or independent comparative superiority. These boundaries guide the language used throughout the report.")
    add_section(doc, "1.5", "Report Organisation")
    add_p(doc, "Chapters 2–5 explain the research context, requirements, architecture and implementation. Chapters 6–8 present the verification outcome and responsible interpretation of results. Chapters 9–10 record execution evidence, limitations and a path to a valid future acceptance result.")


def add_chapter_2(doc: Document) -> None:
    add_chapter(doc, 2, "Literature Review, Existing Solutions and Identified Gap")
    add_section(doc, "2.1", "AutoML Under Bounded Resources")
    add_p(doc, "FLAML is a published lightweight AutoML approach designed to seek accurate configurations under computational constraints [1]. Its use in this project is limited to the O2 reference implementation; this report does not attribute O3’s custom promotion/pruning logic to FLAML. The reference establishes a familiar AutoML comparator, while the proposed layer makes its allocation decisions inspectable in local artefacts.")
    add_section(doc, "2.2", "Multi-Fidelity and Successive Halving")
    add_p(doc, "Successive Halving frames hyperparameter search as allocation of a limited budget across alternatives, eliminating weaker candidates after early measurements [2]. Hyperband generalises this idea through multiple allocation brackets [3]. The O3 implementation follows the simpler progressive-evaluation idea: it samples configured estimator candidates, scores them on validation data at increasing training fractions, and retains top-ranked candidates subject to its promotion policy. It is inspired by this literature but is not presented as an implementation of every feature of those algorithms.")
    add_section(doc, "2.3", "Multi-objective Selection, Calibration and Responsible Evidence")
    add_p(doc, "Model quality alone is insufficient when inference feasibility, search cost or calibration matter. The project therefore separates candidate feasibility from Pareto ranking. Calibration is reported through expected calibration error, while decision thresholds are selected only from validation probabilities. Energy/carbon software proxies are retained as diagnostic estimates; they are not substitutes for a hardware meter. This distinction follows the broader concern that resource claims must identify their measurement boundary and method [6].")
    add_section(doc, "2.4", "Existing-System Limitation and Identified Gap")
    add_table(doc, "Table 2.1: Gap addressed by the proposed work", ["Concern", "Typical weak practice", "Project response"], [
        ["Budget use", "Train all sampled alternatives to the same maximum fidelity.", "Evaluate candidates across configured data fractions and prune lower-ranked ones."],
        ["Selection", "Choose only the largest accuracy/AUC value.", "Apply constraints, compute a Pareto frontier and select a knee point or abstain."],
        ["Traceability", "Summarise a result without raw configuration/evidence context.", "Persist metrics, manifests, search histories, model bundles and database records."],
        ["Sustainability", "Describe estimated energy as measured electricity.", "Label TDP/CPU calculations as proxy estimates and retain unsupported-sensor status."],
        ["Acceptance", "Treat historical test results as independent validation.", "Evidence policy marks reused-partition results exploratory and blocks acceptance."],
    ], [1.25, 2.3, 2.85])
    add_section(doc, "2.5", "Relation to This Project")
    add_p(doc, "The research contribution is engineering-oriented: a modular, testable controller and selection layer around a budget-aware tabular workflow. The contribution is supported by implementation and component evidence. A separate locked-partition protocol is required before comparative performance claims can be promoted to accepted research findings.")


def add_chapter_3(doc: Document) -> None:
    add_chapter(doc, 3, "Requirements Specification and Acceptance Criteria")
    add_section(doc, "3.1", "Functional Requirements")
    add_table(doc, "Table 3.1: Core functional requirements", ["Requirement", "Requirement statement", "Traceability"], [
        ["FR-1", "Validate the registered dataset and prevent use of the duration feature.", "src/data/validator.py; preprocessing.py"],
        ["FR-2", "Run O2 reference AutoML and persist artefacts.", "src/experiments/baseline.py"],
        ["FR-3", "Run O3 promotion/pruning across configured fidelities.", "src/optimization/successive_halving.py"],
        ["FR-4", "Select only feasible full-fidelity candidates or abstain.", "src/optimization/pareto.py"],
        ["FR-5", "Expose predictions and evidence through an HTTP/UI interface.", "src/api/server.py; src/web/index.html"],
        ["FR-6", "Persist experiment, candidate, prediction and acceptance records.", "src/db/database.py"],
    ], [.75, 3.4, 2.25])
    add_section(doc, "3.2", "Non-Functional Requirements")
    add_bullets(doc, [
        "Reproducibility: configuration, dataset fingerprint, split information and software metadata should be written with new runs.",
        "Integrity: a non-PASS acceptance result must not be presented as a PASS; unequal O2/O3 envelopes must be rejected.",
        "Reliability: invalid input must be detected before a search begins, and no partial-fidelity candidate may be selected as a final model.",
        "Usability: the operator should be able to start the dashboard, inspect evidence and submit a validated single-customer prediction.",
    ])
    add_section(doc, "3.3", "Acceptance Criteria and KPI Boundary")
    add_p(doc, "The university acceptance set includes AC-1 to AC-4, KPI-1 to KPI-6 and NT-1 to NT-6. The generated current report—not a previous static report—is the authority used here. Component testing can establish that a module behaves as designed, but it cannot make a cross-method research KPI pass without the required independent and matched evidence.")
    add_table(doc, "Table 3.2: Current formal acceptance status", ["Group", "Current status", "Reason"], [
        ["AC-1", "INCONCLUSIVE", "Partition/leakage component checks passed, but mandatory KPI evidence is not fully PASS."],
        ["AC-2", "INCONCLUSIVE", "Abstention behaviour is verified, but no candidate satisfies all formal operational evidence constraints."],
        ["AC-3", "INVALID", "No stored experiment has a locked independent acceptance partition."],
        ["AC-4", "INCONCLUSIVE", "No complete matched frozen O2/O3 comparison envelope is persisted."],
        ["NT-1…NT-6", "PASS", "Guards block unsupported claims, invalid input, unequal comparisons and incomplete energy evidence."],
        ["KPI-1…KPI-6", "INCONCLUSIVE", "No valid matched independent evidence set is available."],
    ], [.95, 1.2, 4.25])


def add_chapter_4(doc: Document, assets: dict[str, Path]) -> None:
    add_chapter(doc, 4, "System Architecture, Data Design and Engineering Decisions")
    add_section(doc, "4.1", "Layered Architecture")
    add_p(doc, "The design separates data handling, experiment execution, selection, persistence and presentation. This reduces coupling between the O2 reference runner and O3 controller, and allows the negative/acceptance tests to inspect the research contribution independently. Figure 4.1 maps the actual modules rather than a notional cloud deployment.")
    add_figure(doc, assets["architecture"], "Implemented data, search, selection, persistence and presentation layers.", 1)
    add_section(doc, "4.2", "Data Design and Leakage Control")
    add_p(doc, "The registered input is bank/bank-full.csv. The target is y; duration is excluded because it is available only after a marketing call and would inflate a pre-contact prediction task. The splitter uses a stratified 64/16/20 partition with seed 42. Preprocessing is fitted on the train split only, transforming the categorical/numeric inputs into 50 output features in the recorded configuration.")
    add_table(doc, "Table 4.1: Dataset partition contract", ["Partition", "Ratio", "Rows", "Role"], [
        ["Train", "64%", "28,934", "Fit preprocessors and candidate estimators."],
        ["Validation", "16%", "7,234", "Rank candidates, calculate validation metrics and optimise decision threshold."],
        ["Test", "20%", "9,043", "Recorded final evaluation; repeatedly used historically, so exploratory for final acceptance."],
    ], [1.0, .8, .9, 3.7])
    add_section(doc, "4.3", "Multi-Fidelity Decision Flow")
    add_p(doc, "For a starting fidelity r0 = 0.125 and growth factor η = 2, the controller uses r_k = min(1, r0 η^k). At each rung, candidates are evaluated with a stratified training subsample and a validation score. Promotion is a separate decision from final selection: only completed full-fidelity candidates are converted into model candidates for constrained Pareto analysis.")
    add_figure(doc, assets["workflow"], "Configured O3 promotion/pruning schedule and recorded historical run scale.", 2)
    add_section(doc, "4.4", "Selection, Telemetry and Persistence")
    add_p(doc, "The Pareto module first rejects candidates that violate hard constraints, then identifies non-dominated candidates using a quality metric and cost metric. A knee point minimises distance to a normalised utopian point. If no feasible candidate exists, the system abstains. SQLite stores experiments, candidates, prediction logs and acceptance records. The API reads persisted artefacts and does not silently regenerate acceptance evidence on GET requests.")


def add_chapter_5(doc: Document) -> None:
    add_chapter(doc, 5, "System Implementation, Integration and Deployment")
    add_section(doc, "5.1", "Technology Stack")
    add_table(doc, "Table 5.1: Implemented technology stack", ["Layer", "Technology", "Implemented purpose"], [
        ["Language/runtime", "Python", "Experiment orchestration, validation, persistence and API serving."],
        ["ML", "scikit-learn; FLAML", "Preprocessing, estimators, metrics and O2 AutoML baseline."],
        ["Storage", "SQLite", "Experiments, candidates, prediction logs and acceptance records."],
        ["API", "http.server.ThreadingHTTPServer", "Standard-library HTTP server; not FastAPI."],
        ["Frontend", "Static HTML/CSS/JavaScript", "Dashboard navigation, charts and API-driven evidence views."],
        ["Testing", "pytest", "Unit, integration, API and acceptance/negative-test coverage."],
    ], [1.1, 1.55, 3.75])
    add_section(doc, "5.2", "O2 and O3 Module Boundaries")
    add_p(doc, "The O2 path is implemented in src/experiments/baseline.py and invokes the FLAML baseline flow. The O3 path is implemented in src/experiments/multifidelity_experiment.py, which invokes src/optimization/successive_halving.py, converts full-fidelity observations into model candidates, calls src/optimization/pareto.py, refits the selected configuration, evaluates it and persists the resulting artefacts. This separation is also tested by NT-4, which checks that O3 does not delegate its contribution to O2.")
    add_section(doc, "5.3", "Model Interpretation and Thresholding")
    add_p(doc, "The explainability module calculates validation-set permutation importance (five repeats in the recorded path) and a local feature-ablation view. It evaluates a threshold grid from 0.05 to 0.95 on validation probabilities to choose an F1-maximising decision threshold. The resulting threshold is stored with the model bundle. It is a policy choice based on validation data; it does not change the model’s ROC-AUC.")
    add_section(doc, "5.4", "API and Dashboard Integration")
    add_p(doc, "The server dispatches JSON endpoints for overview statistics, experiments, Pareto content, explainability, telemetry, results, acceptance and prediction. The POST prediction path validates a customer record, loads the appropriate saved bundle and returns a probability together with decisions at 0.50 and the stored threshold. The web dashboard fetches these routes and visibly displays the evidence caveat. The local operator command is python scripts/run_dashboard.py; the default port in source is 8000, but a different local port may be selected when one is already occupied.")
    add_section(doc, "5.5", "Deployment Boundary")
    add_p(doc, "The delivered configuration is a local prototype, not a hardened multi-user production service. It has no claim of authentication, cloud scaling, external transaction integration or production data governance. These are explicit deployment gaps rather than omissions hidden by the dashboard interface.")


def add_chapter_6(doc: Document, assets: dict[str, Path]) -> None:
    add_chapter(doc, 6, "Verification, Validation, Security and Operational Reliability")
    add_section(doc, "6.1", "Verification Strategy")
    add_p(doc, "Verification combines focused automated test batches, experiment artefact inspection and the acceptance harness. Recorded test batches total 140 passed tests; this report does not represent those separate bounded runs as a single monolithic test invocation. Tests cover dataset validation, split integrity, preprocessing, metric safety, O2/O3 helpers, selection behaviour, API validation and evidence gates.")
    add_section(doc, "6.2", "Negative Tests and Recovery")
    add_table(doc, "Table 6.1: Negative-test evidence", ["Test", "Status", "Safe behaviour"], [
        ["NT-1", "PASS", "An unsupported O3 contribution claim cannot yield acceptance."],
        ["NT-2", "PASS", "Malformed Bank Marketing data is rejected before a search starts."],
        ["NT-3", "PASS", "Historical evidence is labelled rather than generalised."],
        ["NT-4", "PASS", "Custom controller ownership is confirmed independently of O2."],
        ["NT-5", "PASS", "Unequal budget/parallelism comparisons are rejected."],
        ["NT-6", "PASS", "Incompatible energy/uncertainty evidence remains non-PASS."],
    ], [.8, .8, 4.8])
    add_section(doc, "6.3", "Current Acceptance Decision")
    add_p(doc, "The formal status is intentionally stronger than a dashboard success message: every mandatory criterion, KPI and negative test is evaluated together. Because AC-3 is INVALID and required KPI evidence is not PASS, the current decision is NON_PASS. This reports a methodological gap while preserving the value of the implemented component work.")
    add_figure(doc, assets["acceptance"], "Current AC, NT and KPI status from the evidence-gated acceptance report.", 3)
    add_section(doc, "6.4", "Security and Reliability Boundary")
    add_p(doc, "Input validation rejects incorrect schema/domain data before model execution. Candidate selection guards prevent a partial or infeasible candidate from being silently selected. The prototype’s local HTTP server is not claimed to provide authentication, authorisation, encrypted transport, secrets management or adversarial robustness. Any deployment beyond controlled local demonstration should add these controls and an operational threat model.")


def add_chapter_7(doc: Document) -> None:
    add_chapter(doc, 7, "Results, Performance Evaluation and Discussion")
    add_section(doc, "7.1", "Evidence Classification Before Interpretation")
    add_p(doc, "The following observations come from retained historical/development artefacts. They remain useful for demonstrating workflow execution but cannot be used to declare a formal O3 advantage. The same Bank Marketing test partition has been evaluated repeatedly, and the stored O2/O3 records do not contain a complete matching frozen envelope.")
    add_section(doc, "7.2", "Recorded O3 Development Observation")
    add_table(doc, "Table 7.1: Historical O3 development observation (not acceptance evidence)", ["Artifact", "Recorded value", "Interpretation limit"], [
        ["Experiment ID", "o3_multifidelity_20261127T061540Z_ad02e245", "Historical exploratory artifact."],
        ["Selected family", "Random forest", "Selected within its recorded configured search."],
        ["Test ROC-AUC", "0.7975", "Observed on repeatedly used local test partition; not independent final acceptance."],
        ["Search time", "54.8197 s", "Single recorded development run; not a repeated matched time-to-target study."],
        ["Search events", "24 evaluations; 9 pruned; 3 finalists", "Demonstrates controller trace, not a cross-method KPI result."],
        ["Calibration", "ECE 0.0147", "Recorded estimate, not a matched independent calibration comparison."],
    ], [1.55, 1.45, 3.4])
    add_section(doc, "7.3", "Why a Baseline Comparison Is Not Claimed")
    add_p(doc, "Older artefacts may show a 120.050-second O2 record and a 28.7765-second O3 record. Those numbers are intentionally not used to claim a speed-up because their comparison envelope is not complete and matched. Under the current policy, a valid comparison must record matching dataset identity, split digest, seed, budget, worker configuration, estimator-space assumptions, named resource boundary and evidence classification before any acceptance KPI is calculated.")
    add_section(doc, "7.4", "Threshold and Prediction Demonstration")
    add_p(doc, "The recorded O3 bundle contains an F1-selected threshold of 0.2045. A local example scored at 32.5% positive probability gives NO at the default 0.50 threshold and YES at the stored threshold; observed response latency was 70.77 ms. This illustrates how business decisions depend on threshold policy. It is not presented as a customer-outcome study, calibration guarantee or production SLA.")
    add_section(doc, "7.5", "Discussion")
    add_p(doc, "The implementation demonstrates all steps needed to make a fair future study possible: candidate traces, explicit selection policy, materialised artefacts and guards against invalid comparisons. The research conclusion is deliberately limited: feasibility of the orchestration architecture is demonstrated; a formal performance contribution remains unconfirmed pending an independent, matched evaluation.")


def add_chapter_8(doc: Document) -> None:
    add_chapter(doc, 8, "Outcomes, Impact, Sustainability and Feasibility")
    add_section(doc, "8.1", "Implemented Outcomes")
    add_bullets(doc, [
        "A working tabular-model workflow that validates data, excludes duration, creates reproducible development splits and stores model artefacts.",
        "A separately testable multi-fidelity controller with promotion/pruning mechanics and full-fidelity-only selection.",
        "Constrained Pareto selection with a documented abstention path, rather than forced selection of an infeasible model.",
        "A local dashboard/API path that makes experiment and acceptance state inspectable for demonstrations and viva discussion.",
    ])
    add_section(doc, "8.2", "Sustainability Claim Boundary")
    add_p(doc, "The O3 path can estimate energy using runtime, process CPU utilisation, logical CPU count, an idle-power value, maximum TDP and a declared grid carbon-intensity factor. Formally, the proxy uses P = P_idle + (P_TDP − P_idle)u and E_proxy = P × t, where u is normalised CPU utilisation. The code labels the result proxy_estimated because the Windows evaluation environment did not provide a direct electricity counter. Therefore this report does not claim measured energy savings, carbon reduction or comparative sustainability superiority.")
    add_section(doc, "8.3", "Practical Feasibility")
    add_p(doc, "The prototype is feasible for a local controlled demonstration: it uses conventional Python libraries, file-based artefacts, SQLite and a browser-accessible server. The design is not yet organisationally deployable because it needs a security model, data-governance plan, load testing, monitoring policy and independent acceptance protocol. In a bank setting, any model output must also be reviewed within domain policy, human decision processes and fairness/legal obligations.")
    add_section(doc, "8.4", "Path to Sustainable Validation")
    add_p(doc, "A future study should collect matched repeated O2/O3 runs under one hardware/resource boundary and one energy method. Direct measurement, for example an available hardware counter or a calibrated external meter, should replace the proxy if an energy claim is required. The change would make the system’s environmental reporting more defensible rather than merely more favourable.")


def add_chapter_9(doc: Document) -> None:
    add_chapter(doc, 9, "Project Execution, Review-Gate Closure and Team Contributions")
    add_section(doc, "9.1", "Execution Artefacts")
    add_p(doc, "The repository retains source modules, configuration, tests, experiment metrics, model bundles, prediction files, an SQLite database, evidence manifest, acceptance report and operating documentation. The evidence manifest makes clear that existing records are preserved rather than retroactively altered to satisfy a missing acceptance protocol.")
    add_section(doc, "9.2", "Review-Gate Closure")
    add_table(doc, "Table 9.1: Current review-gate status", ["Gate", "Status", "Evidence / remaining work"], [
        ["Prototype integration", "Implemented", "Data pipeline, O2/O3 runners, selection, persistence, API and dashboard are integrated."],
        ["Component verification", "Completed in bounded batches", "Recorded batches total 140 passed tests; current source and evidence reports provide traceability."],
        ["Evidence correction", "Completed", "Acceptance guards distinguish historical exploratory records from independent acceptance evidence."],
        ["Formal comparative acceptance", "Open", "Obtain a locked partition and collect matched O2/O3 evidence under the frozen envelope."],
        ["Faculty certification", "Pending", "Guide/HOD/examiner completion and signatures must be obtained separately."],
    ], [1.6, 1.45, 3.35])
    add_section(doc, "9.3", "Contribution Record")
    add_p(doc, "The indicative contribution areas are recorded in Table FM.4. The team should replace or confirm this working record before final submission. This report intentionally avoids asserting unverified percentages, guide approvals or signed contributions.")


def add_chapter_10(doc: Document) -> None:
    add_chapter(doc, 10, "Conclusions, Contributions, Limitations and Future Work")
    add_section(doc, "10.1", "Conclusion")
    add_p(doc, "This project delivers a budget-aware AutoML prototype in which a FLAML reference workflow is placed beside a custom multi-fidelity orchestration layer. The implementation demonstrates data validation, leakage control, progressive candidate evaluation, full-fidelity selection, Pareto reasoning, telemetry, explainability, persistence and an operator-facing interface. Its most important engineering contribution is not an unsupported performance slogan but an auditable workflow that refuses to turn incomplete evidence into an acceptance claim.")
    add_section(doc, "10.2", "Contributions")
    add_bullets(doc, [
        "Independent Successive Halving controller and explicit candidate-promotion trace rather than opaque backend delegation.",
        "Constraint-aware Pareto selection with full rejection auditing and safe abstention behaviour.",
        "Evidence policy and acceptance guards that prevent repeated local test evidence, unequal envelopes or incompatible energy methods from producing a false PASS.",
        "Integrated local API/dashboard demonstration path linked to persisted experiment and acceptance artefacts.",
    ])
    add_section(doc, "10.3", "Limitations")
    add_p(doc, "The benchmark partition has been reused, so recorded results are exploratory. No locked independent acceptance dataset exists in the current artefacts. The comparative O2/O3 envelope is incomplete, timing trials are insufficient for a distributional claim and direct hardware energy is unavailable. The prototype has not been validated across domains or hardened for production deployment. These limitations mean that the final acceptance status remains NON_PASS, even though the software components execute.")
    add_section(doc, "10.4", "Future Work")
    add_table(doc, "Table 10.1: Prioritised future work", ["Priority", "Action", "Expected evidence"], [
        ["1", "Obtain an assessor-controlled or new locked acceptance partition before test inference.", "Valid AC-3 foundation and independent evidence provenance."],
        ["2", "Run O2 and O3 with identical dataset/split/seed/budget/workers/space/boundary.", "Matched comparison envelope for KPI calculation."],
        ["3", "Collect the required repeated timing trials and raw records.", "Distributional time-to-target evidence rather than a single runtime."],
        ["4", "Use a comparable direct energy method where available.", "Defensible measured energy/carbon evidence."],
        ["5", "Evaluate new datasets and add security/deployment controls.", "External validity and operational readiness evidence."],
    ], [.7, 3.65, 2.05])


def add_references(doc: Document) -> None:
    doc.add_page_break()
    add_front_title(doc, "References")
    references = [
        "[1] C. Wang, Q. Wu, M. Weimer and E. Zhu, “FLAML: A Fast and Lightweight AutoML Library,” Proceedings of Machine Learning and Systems, vol. 3, 2021. Available: https://proceedings.mlsys.org/paper_files/paper/2021/hash/1ccc3bfa05cb37b917068778f3c4523a-Abstract.html",
        "[2] K. Jamieson and A. Talwalkar, “Non-stochastic Best Arm Identification and Hyperparameter Optimization,” Proceedings of the 19th International Conference on Artificial Intelligence and Statistics, PMLR 51, pp. 240–248, 2016. Available: https://proceedings.mlr.press/v51/jamieson16.html",
        "[3] L. Li, K. Jamieson, G. DeSalvo, A. Rostamizadeh and A. Talwalkar, “Hyperband: A Novel Bandit-Based Approach to Hyperparameter Optimization,” Journal of Machine Learning Research, vol. 18, no. 185, pp. 1–52, 2018. Available: https://jmlr.org/beta/papers/v18/16-558.html",
        "[4] UCI Machine Learning Repository, “Bank Marketing,” Dataset 222. Available: https://archive.ics.uci.edu/dataset/222/bank+marketing. DOI: 10.24432/C5K306.",
        "[5] S. Moro, P. Cortez and P. Rita, “A data-driven approach to predict the success of bank telemarketing,” Decision Support Systems, vol. 62, pp. 22–31, 2014. DOI: 10.1016/j.dss.2014.03.001.",
        "[6] R. Schwartz, J. Dodge, N. A. Smith and O. Etzioni, “Green AI,” Communications of the ACM, vol. 63, no. 12, pp. 54–63, 2020. DOI: 10.1145/3381831.",
        "[7] F. Pedregosa et al., “Scikit-learn: Machine Learning in Python,” Journal of Machine Learning Research, vol. 12, pp. 2825–2830, 2011.",
        "[8] C. Guo, G. Pleiss, Y. Sun and K. Q. Weinberger, “On Calibration of Modern Neural Networks,” Proceedings of the 34th International Conference on Machine Learning, PMLR 70, pp. 1321–1330, 2017.",
        "[9] Project repository, “Evidence Manifest and Current Acceptance Report,” docs/EVIDENCE_MANIFEST.md and results/acceptance/acceptance_report_current.json, accessed 28 November 2026.",
    ]
    for ref in references:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(.32)
        p.paragraph_format.first_line_indent = Inches(-.32)
        p.paragraph_format.space_after = Pt(7)
        p.paragraph_format.line_spacing = 1.15
        r = p.add_run(ref)
        r.font.name = "Times New Roman"
        r.font.size = Pt(10.5)


def add_appendices(doc: Document) -> None:
    doc.add_page_break()
    add_front_title(doc, "Appendices")
    add_section(doc, "Appendix A", "Objective-to-Evidence Traceability")
    add_table(doc, "Table A.1: Objective-to-evidence traceability", ["Objective", "Primary source", "Current state"], [
        ["O1", "src/data/*; configs/multifidelity.yaml; tests", "Implemented component behaviour; development evidence."],
        ["O2", "src/experiments/baseline.py; results/metrics", "Reference runner and historical exploratory records."],
        ["O3", "src/optimization/successive_halving.py; multifidelity_experiment.py", "Custom controller implemented; performance acceptance pending."],
        ["O4", "src/optimization/pareto.py; telemetry.py; explainability.py", "Selection/proxy reporting implemented; direct energy unavailable."],
        ["O5", "src/api/server.py; src/web/index.html; acceptance report", "Local operational interface and evidence gate implemented."],
    ], [.65, 3.1, 2.65])
    add_section(doc, "Appendix B", "Operator Quick Guide")
    add_table(doc, "Table A.2: Reproducibility and demonstration commands", ["Purpose", "Command / action"], [
        ["Run bounded tests", ".\\.venv\\Scripts\\python.exe -m pytest -q"],
        ["Regenerate acceptance report", ".\\.venv\\Scripts\\python.exe scripts\\run_acceptance.py --output results\\acceptance\\acceptance_report_current.json"],
        ["Start dashboard", ".\\.venv\\Scripts\\python.exe scripts\\run_dashboard.py"],
        ["Open dashboard", "Browse to the printed local URL; default source port is 8000 unless another port is selected."],
        ["Predict sample customer", ".\\.venv\\Scripts\\python.exe scripts\\predict_customer.py --sample"],
    ], [2.1, 4.3])
    add_p(doc, "If the acceptance command exits non-zero while the result is NON_PASS, that is expected behaviour. Do not suppress the exit code or relabel the report as PASS.")
    add_section(doc, "Appendix C", "Submission Completion Checklist")
    add_bullets(doc, [
        "Confirm guide designation, signature fields, HOD/examiner fields and date before submitting.",
        "Open the DOCX in Microsoft Word; update all fields with Ctrl+A then F9 and save after checking the table of contents.",
        "Retain the source asset folder and report-generation guide with the editable document.",
        "Do not replace the NON_PASS wording unless a new current acceptance report with valid evidence supports a changed conclusion.",
    ])


def build() -> Path:
    if not TEMPLATE.exists():
        raise FileNotFoundError(f"Required college template not found: {TEMPLATE}")
    if not ACCEPTANCE.exists():
        raise FileNotFoundError(f"Required current acceptance evidence not found: {ACCEPTANCE}")
    evidence = json.loads(ACCEPTANCE.read_text(encoding="utf-8"))
    if evidence.get("overall_status") != "NON_PASS":
        raise RuntimeError("This report generator is intentionally calibrated for the current NON_PASS evidence report; revise text only after an audited status change.")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    assets = make_assets()
    doc = Document(TEMPLATE)
    update_cover(doc)
    set_doc_defaults(doc)
    # Preserve the supplied template's exact cover and inner-title geometry.
    # The trailing template section is the deliberately blank content section
    # following the inner title, so it becomes the preliminary-matter section.
    add_front_matter(doc)
    prelim = doc.sections[-1]
    set_page_geometry(prelim)
    set_page_numbering(prelim, "lowerRoman", 1)
    add_footer_page_number(prelim)
    main = doc.add_section(WD_SECTION.NEW_PAGE)
    set_page_geometry(main)
    main.header.is_linked_to_previous = False
    main.footer.is_linked_to_previous = False
    set_page_numbering(main, "decimal", 1)
    add_footer_page_number(main)
    add_chapter_1(doc)
    add_chapter_2(doc)
    add_chapter_3(doc)
    add_chapter_4(doc, assets)
    add_chapter_5(doc)
    add_chapter_6(doc, assets)
    add_chapter_7(doc)
    add_chapter_8(doc)
    add_chapter_9(doc)
    add_chapter_10(doc)
    add_references(doc)
    add_appendices(doc)
    doc.save(OUTPUT)
    guide = OUT_DIR / "KLCAP-2026-00160_Submission_Report_UPDATE_GUIDE.md"
    guide.write_text(
        "# Submission report update guide\n\n"
        "- Generated source: `scripts/build_submission_report.py`.\n"
        "- Editable report: `KLCAP-2026-00160_Submission_Report.docx`.\n"
        "- Open in Microsoft Word, press Ctrl+A then F9 to update the TOC field, check page count, then save/export PDF.\n"
        "- Keep the formal evidence wording aligned with `results/acceptance/acceptance_report_current.json`. It is currently `NON_PASS`.\n"
        "- Do not overwrite the legacy reports; this submission copy is deliberately separate.\n"
        "- Figure PNG and editable SVG source files are in `KLCAP-2026-00160_Submission_Report_assets/`.\n",
        encoding="utf-8",
    )
    print(OUTPUT)
    return OUTPUT


if __name__ == "__main__":
    build()
