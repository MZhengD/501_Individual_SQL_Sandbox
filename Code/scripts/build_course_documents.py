"""Build editable DataRecon course proposal, report, starter report, and presentation files.

All figures are generated from the project's own flow/design and measured CSV outputs.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from typing import Iterable

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from pptx import Presentation
from pptx.dml.color import RGBColor as PPTColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches as PptInches, Pt as PptPt

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "Docs"
PROPOSAL = ROOT / "Proposal"
REPORT = ROOT / "Report"
PRESENTATION = ROOT / "Presentation"
FIGURES = REPORT / "Figures"

NAVY = "173B57"
BLUE = "2F6B8A"
TEAL = "2A7F78"
GREY = "5B6570"
LIGHT = "EAF0F4"
PALE = "F4F7F9"
RED = "A33A3A"


def shade_cell(cell, fill: str):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_text(cell, text: str, *, bold=False, color=GREY, size=8.5):
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(1)
    run = p.add_run(str(text))
    run.bold = bold
    run.font.name = "Arial"
    run.font.size = Pt(size)
    run.font.color.rgb = RGBColor.from_string(color)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def set_repeat_table_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)


def set_cell_margins(cell, top=70, start=90, bottom=70, end=90):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for m, v in [("top", top), ("start", start), ("bottom", bottom), ("end", end)]:
        node = tc_mar.find(qn(f"w:{m}"))
        if node is None:
            node = OxmlElement(f"w:{m}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(v))
        node.set(qn("w:type"), "dxa")


def format_doc(doc: Document, *, font_size=10, margins=(0.65, 0.65, 0.72, 0.72)):
    sec = doc.sections[0]
    sec.top_margin = Inches(margins[0])
    sec.bottom_margin = Inches(margins[1])
    sec.left_margin = Inches(margins[2])
    sec.right_margin = Inches(margins[3])
    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Arial"
    normal.font.size = Pt(font_size)
    normal.font.color.rgb = RGBColor.from_string("222222")
    normal.paragraph_format.space_after = Pt(4)
    normal.paragraph_format.line_spacing = 1.03
    for name, size, color in [("Title", 22, NAVY), ("Heading 1", 13, NAVY), ("Heading 2", 11, BLUE), ("Heading 3", 10, TEAL)]:
        style = styles[name]
        style.font.name = "Arial"
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor.from_string(color)
        style.paragraph_format.space_before = Pt(8 if name != "Title" else 0)
        style.paragraph_format.space_after = Pt(3)
        style.paragraph_format.keep_with_next = True
    # Header/footer with page number field.
    header = sec.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    hr = header.add_run("DAT RECON LITE  |  CDT501  |  DRAFT")
    hr.font.name = "Arial"; hr.font.size = Pt(8); hr.font.color.rgb = RGBColor.from_string(GREY)
    footer = sec.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fr = footer.add_run("DataRecon Lite — working draft  •  Page ")
    fr.font.name = "Arial"; fr.font.size = Pt(8); fr.font.color.rgb = RGBColor.from_string(GREY)
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    footer._p.append(fld)


def add_paragraph(doc, text: str, *, bold_prefix=None, italic=False, size=None, color=None, alignment=None):
    p = doc.add_paragraph()
    if alignment is not None:
        p.alignment = alignment
    p.paragraph_format.widow_control = True
    p.paragraph_format.space_after = Pt(4)
    if bold_prefix and text.startswith(bold_prefix):
        r = p.add_run(bold_prefix); r.bold = True
        r2 = p.add_run(text[len(bold_prefix):]); runs = [r, r2]
    else:
        runs = [p.add_run(text)]
    for r in runs:
        r.font.name = "Arial"
        if size: r.font.size = Pt(size)
        if color: r.font.color.rgb = RGBColor.from_string(color)
        if italic: r.italic = True
    return p


def add_bullets(doc, items: Iterable[str], *, style="List Bullet", size=9.4):
    for item in items:
        p = doc.add_paragraph(style=style)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.left_indent = Inches(0.22)
        r = p.add_run(item); r.font.name = "Arial"; r.font.size = Pt(size)


def add_numbered(doc, items: Iterable[str], size=9.4):
    add_bullets(doc, items, style="List Number", size=size)


def add_table(doc, headers, rows, widths=None, size=8.1):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = table.rows[0]
    set_repeat_table_header(hdr)
    for i, h in enumerate(headers):
        set_cell_text(hdr.cells[i], h, bold=True, color="FFFFFF", size=size)
        shade_cell(hdr.cells[i], NAVY)
        set_cell_margins(hdr.cells[i])
        if widths: hdr.cells[i].width = Inches(widths[i])
    for ridx, row in enumerate(rows):
        cells = table.add_row().cells
        for i, val in enumerate(row):
            set_cell_text(cells[i], str(val), size=size)
            set_cell_margins(cells[i])
            if ridx % 2 == 1:
                shade_cell(cells[i], PALE)
            if widths: cells[i].width = Inches(widths[i])
    doc.add_paragraph().paragraph_format.space_after = Pt(1)
    return table


def add_caption(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(5)
    r = p.add_run(text); r.italic = True; r.font.name = "Arial"; r.font.size = Pt(8); r.font.color.rgb = RGBColor.from_string(GREY)


def add_cover(doc, title, subtitle, doc_type):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(32)
    r = p.add_run("CDT501 GROUP PROJECT")
    r.bold = True; r.font.name = "Arial"; r.font.size = Pt(12); r.font.color.rgb = RGBColor.from_string(BLUE)
    p = doc.add_paragraph(style="Title")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(18)
    p.add_run(title)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(subtitle); r.font.name = "Arial"; r.font.size = Pt(12); r.font.color.rgb = RGBColor.from_string(GREY)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(12)
    r = p.add_run(doc_type); r.bold = True; r.font.name = "Arial"; r.font.size = Pt(10); r.font.color.rgb = RGBColor.from_string(RED)
    doc.add_paragraph()
    add_table(doc, ["Course field", "Information to complete"], [
        ["Group number", "[Complete with the actual assigned group number]"],
        ["Section", "[Complete with the actual section]"],
        ["Submission date", "[Complete before submission]"],
        ["Instructor / TA approval of project scope", "PENDING — attach written approval if DataRecon replaces SchemaGuard Lite"],
    ], widths=[2.1, 4.6], size=8.7)
    doc.add_heading("Group members and contributions", level=2)
    add_table(doc, ["Member", "Name / Student ID", "Actual contribution (complete truthfully)"], [
        ["1", "[Name / ID]", "[Actual contribution]"],
        ["2", "[Name / ID]", "[Actual contribution]"],
        ["3", "[Name / ID]", "[Actual contribution]"],
        ["4", "[Name / ID]", "[Actual contribution]"],
        ["5", "[Name / ID]", "[Actual contribution]"],
        ["6", "[Name / ID]", "[Actual contribution]"],
    ], widths=[0.7, 2.0, 4.0], size=7.6)
    add_paragraph(doc, "Submission note: this is an editable draft. Replace every bracketed field, attach the scope approval, verify group contributions, and complete authentic live-demo and agent-conversation evidence before submission.", italic=True, size=8.2, color=RED)
    doc.add_page_break()


def build_scope_request():
    doc = Document(); format_doc(doc, font_size=10, margins=(0.7,0.7,0.8,0.8))
    doc.add_heading("CDT501 Project Scope Change Request", 0)
    add_paragraph(doc, "Status: DRAFT FOR INSTRUCTOR / TA REVIEW — NOT APPROVED", bold_prefix="Status:", color=RED)
    doc.add_heading("1. Original approved project", level=1)
    add_paragraph(doc, "The original Proposal 2.0 identifies SchemaGuard Lite — CSV Schema Drift Detection and Compatibility Checker. Its primary technical problem is schema-level change detection between CSV versions, including field additions/removals, inferred type changes, null-ratio changes, and compatibility classification.")
    doc.add_heading("2. Proposed revised project", level=1)
    add_paragraph(doc, "DataRecon Lite — CSV Record Reconciliation and Comparison Tool. The revised prototype compares two CSV exports using user-selected single or composite keys and comparison fields. It identifies unique-key matches, identical and discrepant records, records present only in one source, duplicate keys, missing keys, and ambiguous counterparts that cannot be safely paired.")
    doc.add_heading("3. Why this is a material scope change", level=1)
    add_paragraph(doc, "The proposed revision changes the primary unit of analysis from schema structure to individual records. It changes the research problem, core algorithms, outputs, dataset, Ground Truth, baselines, metrics, and prior-art domain. It should therefore be treated as a scope change requiring approval, not assumed to be a minor extension.")
    add_table(doc, ["Dimension", "SchemaGuard Lite", "DataRecon Lite"], [
        ["Primary unit", "CSV schema / columns", "CSV data records"],
        ["Core operation", "Schema drift comparison", "Key-based record reconciliation"],
        ["Outputs", "SAFE / WARNING / BREAKING", "IDENTICAL / DISCREPANT / ONLY_IN_A / ONLY_IN_B / duplicate / missing / ambiguous"],
        ["Dataset", "Schema-pair benchmark", "Record reconciliation cases with independent Ground Truth"],
        ["Baseline", "Schema comparison baselines", "Direct Pandas outer-merge baseline"],
        ["Metrics", "Schema change classification", "Pair matching, discrepancy, one-sided, duplicate, missing, false automatic match, runtime"],
    ], widths=[1.2,2.7,2.8], size=8)
    doc.add_heading("4. Reuse and new work", level=1)
    add_bullets(doc, [
        "Reusable: the CSV validation component, Python environment conventions, Streamlit framework, Git practices, and general test infrastructure.",
        "New/rewritten: record matching engine, duplicate/missing-key policy, ambiguous-counterpart reporting, structured reconciliation run report, new dataset and Ground Truth, new baseline, new metrics, and new prior-art analysis.",
        "Not transferable as DataRecon evidence: old SchemaGuard 60-pair schema dataset, old SchemaGuard B0/B1/B2 results, old SchemaGuard performance measurements, and old SchemaGuard Agent Errors.",
    ])
    doc.add_heading("5. How the revised project will still meet CDT501 expectations", level=1)
    add_bullets(doc, [
        "A working software prototype with local CSV upload, reconciliation, result inspection, and exports.",
        "A reproducible synthetic benchmark with independent scenario-based Ground Truth.",
        "A direct Pandas outer-merge baseline and explicit metrics.",
        "At least three related patent families with claim-level technical comparison and related tools.",
        "Documented AI-assisted implementation, actual errors, human decisions, and regression tests.",
        "An eight-chapter report and 15-minute presentation with a live demonstration.",
    ])
    doc.add_heading("6. Requested decision", level=1)
    add_paragraph(doc, "Please confirm whether DataRecon Lite may replace SchemaGuard Lite as the final CDT501 project topic. If not, please indicate whether the student must retain SchemaGuard Lite as the official topic and treat DataRecon Lite as a separate extension/prototype.")
    add_table(doc, ["Approval item", "Instructor / TA response"], [
        ["DataRecon Lite approved as replacement topic?", "[Yes / No / Conditional]"],
        ["Required changes or limitations", "[Complete by instructor / TA]"],
        ["Name / role", "[Complete]"],
        ["Date", "[Complete]"],
    ], widths=[3.2,3.4], size=8.5)
    out = PROPOSAL / "DATARECON_SCOPE_CHANGE_REQUEST_DRAFT.docx"
    doc.save(out)
    return out


def build_proposal_draft():
    doc=Document(); format_doc(doc,font_size=10,margins=(0.7,0.7,0.8,0.8))
    p=doc.add_paragraph(style="Title"); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.add_run("DataRecon Lite")
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    r=p.add_run("CSV Record Reconciliation and Comparison Tool"); r.bold=True; r.font.size=Pt(13)
    add_paragraph(doc,"DRAFT PROPOSAL v1.0 — SUBJECT TO INSTRUCTOR / TA APPROVAL",alignment=WD_ALIGN_PARAGRAPH.CENTER,color=RED)
    add_paragraph(doc,"Course: CDT501 Group Project",alignment=WD_ALIGN_PARAGRAPH.CENTER)
    add_paragraph(doc,"Group number / Section / Members: [Complete with actual course information]",alignment=WD_ALIGN_PARAGRAPH.CENTER)
    doc.add_heading("1. Project overview",level=1)
    add_paragraph(doc,"DataRecon Lite is a local, deterministic web prototype for reconciling two CSV data exports. A user uploads Source A and Source B, selects one or more shared key columns and comparison fields, and receives a structured report of unique matched records, identical/discrepant pairs, records present only in one source, duplicate-key groups, missing-key records, and ambiguous counterparts. The current scope deliberately avoids fuzzy matching, AI matching, automated corrections, and cloud/database integrations.")
    doc.add_heading("2. Problem statement and motivation",level=1)
    add_paragraph(doc,"When two systems export related operational records, analysts may need to determine which rows correspond and where their field values disagree. Manual spreadsheet comparison can be inconsistent, especially when keys are duplicated or blank. A naïve outer merge can produce many-to-many pairings for duplicate keys and can match null keys in Pandas. DataRecon Lite aims to make these conditions explicit and reviewable rather than silently treating them as valid matches.")
    add_paragraph(doc,"The order-export example is a plausible use case. No real-user interviews or production dataset validation are claimed in this proposal draft.")
    doc.add_heading("3. Aim and objectives",level=1)
    add_paragraph(doc,"Aim: design, implement, and evaluate a deterministic CSV record-reconciliation prototype that makes matching and ambiguity outcomes explicit.")
    add_numbered(doc,[
        "Implement CSV input validation and explicit user-selected key/comparison fields.",
        "Match only unique, nonblank keys after configured exact normalization.",
        "Identify identical and discrepant matched records at the selected-field level.",
        "Report one-sided records, duplicate-key groups, missing-key rows, and ambiguous counterparts.",
        "Provide structured JSON and CSV outputs with run metadata and error/warning information.",
        "Evaluate the prototype against a direct Pandas outer-merge baseline using independent synthetic Ground Truth and performance measurements.",
    ])
    doc.add_heading("4. Research questions",level=1)
    add_paragraph(doc,"Main RQ: How effectively can a deterministic key-based reconciliation system identify matched records, field-level discrepancies, unmatched records, duplicate keys, missing keys, and ambiguous counterparts between two CSV data sources?")
    add_bullets(doc,[
        "RQ1 — Reconciliation accuracy: Can the system correctly identify unique matched pairs, discrepant pairs, and records present in only one source?",
        "RQ2 — Ambiguity handling: Does explicitly quarantining duplicate and missing keys reduce false automatic matches compared with a direct outer-merge baseline?",
        "RQ3 — Processing efficiency: How does in-memory reconciliation time change as the number of records increases?",
    ])
    doc.add_heading("5. Technical scope and architecture",level=1)
    add_paragraph(doc,"The implementation uses Python, pandas, Streamlit, and pytest. The architecture includes a CSV validation layer, record matching engine, field comparison engine, result classification, structured run-report generator, and export layer. The matching policy is deterministic: duplicate keys are not auto-paired; missing keys are isolated; a unique counterpart opposite a duplicate group is labelled ambiguous.")
    if (FIGURES/"datarecon_architecture.png").exists():
        doc.add_picture(str(FIGURES/"datarecon_architecture.png"),width=Inches(6.3)); add_caption(doc,"Figure 1. Proposed DataRecon Lite record-reconciliation workflow.")
    doc.add_heading("6. Dataset and evaluation method",level=1)
    add_paragraph(doc,"The current prototype package includes 60 synthetic CSV pairs across 10 controlled scenario categories, with six cases per category. Ground Truth is written from scenario specifications independently of engine predictions and validated by a separate script. The programmatic baseline is a direct Pandas outer merge using the same selected keys and comparison fields. Metrics include pair-matching Precision/Recall/F1, discrepancy-pair Precision/Recall/F1, one-sided-record F1, duplicate/missing/ambiguous detection, exact-case accuracy, false automatic match rate, and runtime.")
    doc.add_heading("7. Prior art and related technology",level=1)
    add_paragraph(doc,"The project will compare claim-level patent material on data reconciliation, duplicate-record detection, and entity resolution, including U.S. Patent Application Publications US20050055324A1, US20100005048A1, US20180197113A1, and US20200401569A1. It will also compare direct Pandas merge, csv-diff, OpenRefine reconciliation, and SchemaGlow as an adjacent schema-level tool. The comparison is technical background only and is not a legal opinion.")
    doc.add_heading("8. Evaluation and expected deliverables",level=1)
    add_bullets(doc,[
        "Working Streamlit prototype with CSV upload, configuration, reconciliation results, and JSON/CSV exports.",
        "Unit, integration, and browser tests with authentic execution logs and screenshots.",
        "Independent synthetic benchmark, Ground Truth, baseline results, and performance measurements.",
        "Prior-art comparison and APA 7 reference list.",
        "Eight-chapter group report and 15-minute presentation/live demo.",
        "Documented AI-assisted defects, human decisions, corrections, and regression evidence.",
    ])
    doc.add_heading("9. Risks and limitations",level=1)
    add_table(doc,["Risk", "Mitigation"],[
        ["Topic change not approved", "Obtain written instructor/TA confirmation before treating DataRecon as replacement."],
        ["Synthetic benchmark overstates generality", "Label data synthetic; add limitations; avoid real-user claims."],
        ["Duplicate/null semantics misunderstood", "Freeze explicit key policy and test each edge case."],
        ["Browser evidence missing", "Run Playwright/manual UI tests on a full local environment and save authentic screenshots."],
        ["Insufficient AI error evidence", "Capture authentic agent conversations during actual correction; never manufacture errors."],
    ],widths=[2.2,4.4],size=8.5)
    doc.add_heading("10. Approval status",level=1)
    add_paragraph(doc,"This is a draft scope-change proposal. The original SchemaGuard Lite Proposal 2.0 remains preserved. DataRecon Lite must not be treated as the approved replacement topic until written instructor/TA approval is attached.",color=RED)
    out=PROPOSAL/"DATARECON_PROJECT_PROPOSAL_v1.0_DRAFT.docx"; doc.save(out); return out


def build_group_report():
    doc=Document(); format_doc(doc,font_size=9.5,margins=(0.58,0.58,0.67,0.67))
    add_cover(doc,"DataRecon Lite","CSV Record Reconciliation and Comparison Tool","GROUP REPORT — DRAFT / SCOPE APPROVAL PENDING")
    doc.add_heading("1. Introduction",level=1)
    add_paragraph(doc,"Organisations often compare CSV exports produced by separate operational systems. Analysts need to determine which records correspond, which matched records contain different values, and which records appear in only one source. Duplicate identifiers and blank keys complicate this task: a direct join can create multiple pairings or treat missing identifiers as if they were valid keys. Record linkage and duplicate detection are established research areas (Fellegi & Sunter, 1969; Elmagarmid et al., 2007).")
    add_paragraph(doc,"DataRecon Lite is a local Streamlit prototype for deterministic record-level reconciliation. It accepts two CSV files, allows users to select single or composite keys and comparison fields, and reports identical/discrepant matched records, one-sided records, duplicate-key groups, missing-key rows, and unique counterparts blocked by duplicates in the other source. The intended use case is the comparison of order or inventory exports; this is a plausible use case rather than a claim based on real-user interviews.")
    add_paragraph(doc,"The main research question is: how effectively can a deterministic key-based tool identify matched records and discrepancies between two CSV sources while avoiding unsafe automatic matches where keys are duplicated or missing? The objectives are to implement an explainable reconciliation workflow, make ambiguous cases explicit, and compare its outputs with a direct Pandas outer-merge baseline on a controlled synthetic benchmark.")

    doc.add_heading("2. Background and Prior Art",level=1)
    add_paragraph(doc,"Prior research distinguishes record linkage, entity resolution, and duplicate-record detection. Fellegi and Sunter (1969) formalised probabilistic record linkage; later surveys describe a range of blocking, similarity, and classification methods (Elmagarmid et al., 2007; Christen, 2012). DataRecon takes a narrower deterministic approach: the user supplies an exact key, and the tool does not infer entity identity from fuzzy similarity.")
    add_table(doc,["Patent family / grant", "Claim-level technical focus", "Difference from DataRecon"],[
        ["US20050055324A1 / US7289974B2", "Rule-driven reconciliation: retrieve linked data from sources, apply reconciliation rules, compare results, and confirm agreement.", "Source/rule result reconciliation, not selected-key row pairing."],
        ["US20100005048A1 / US8838549B2", "Standardise fields, derive matching attributes/keys, group candidate records, and detect duplicates.", "Uses richer duplicate-detection logic; DataRecon quarantines duplicate keys rather than scoring/removing records."],
        ["US20180197113A1 / US11379754B2", "Extract tokens, normalise records, resolve entities across sources, and optionally enrich from additional sources.", "Entity-resolution/enrichment workflow; DataRecon performs exact local CSV matching only."],
        ["US20200401569A1 / US11573943B2", "Hash and analyse source/destination database table data under reconciliation rules, then produce suggestions.", "Database/table-level reconciliation; DataRecon reports CSV row-level matches and field differences."],
    ],widths=[1.55,2.75,2.3],size=7.3)
    add_paragraph(doc,"Existing tools occupy related but different points in the design space. `pandas.merge` provides relational joins and an outer-merge indicator, but Pandas warns that null keys in both inputs match each other, unlike common SQL semantics; many-to-many duplicate keys can expand into multiple pairs. `csv-diff` compares files using an explicit key, OpenRefine supports reconciliation against external services with human review, and SchemaGlow focuses on schema-level structural differences rather than row-level record reconciliation. These tools are treated as related prior art, not as all being directly benchmarked.")

    doc.add_heading("3. Technical Problem",level=1)
    add_paragraph(doc,"The input problem is to compare two CSV tables that share one or more user-selected key columns. A valid unique key can identify a candidate record pair, but a duplicated key does not uniquely identify a row, and a missing key cannot safely identify a row at all. A system that blindly joins all keys may produce a many-to-many expansion or match null values. Field differences must also be distinguished from missing records: two rows can share a key but disagree on one or more compared fields.")
    add_bullets(doc,[
        "Key ambiguity: duplicate values in either source prevent a unique one-to-one pairing.",
        "Missing identity: blank/whitespace-only selected key components are not valid match identifiers.",
        "Field discrepancy: matched records may differ in amount, status, customer, or other selected fields.",
        "One-sided records: a key may exist in only one source.",
        "Normalization: trimming or case-folding can affect exact matching and must be explicit and reproducible.",
    ],size=9)
    add_paragraph(doc,"The MVP does not perform fuzzy matching, automatic correction, authority-source selection, or database/API integration. Its output is a diagnostic report for human investigation, not an assertion that one source is correct.")

    doc.add_heading("4. Technical Solution",level=1)
    add_paragraph(doc,"The implementation uses Python and pandas for CSV handling, Streamlit for the local interface, and pytest for automated tests. The reused CSV validator checks file format and configured size/shape limits. The DataRecon engine normalises selected keys, separates missing keys, groups duplicate keys, matches unique keys present in both sources, compares selected fields, and reports one-sided and ambiguous records. A run-report layer adds a unique Run ID, timestamp, input filenames and SHA-256 hashes, configuration, summary, errors, and warnings.")
    doc.add_picture(str(FIGURES/"datarecon_architecture.png"),width=Inches(6.25))
    add_caption(doc,"Figure 1. DataRecon Lite processing flow. Duplicate and missing keys are not automatically paired.")
    add_paragraph(doc,"All row references use 1-based logical data-record ordinals; the CSV header is excluded and parser-skipped blank physical lines are not counted. A failed validation or processing run has no result payload, so partial work is not presented as a successful reconciliation. The JSON report contains run metadata and the complete result; CSV output contains row-level classifications; a separate issues CSV contains structured errors and warnings without raw source-file bytes.")

    doc.add_heading("5. Implementation with the Coding Agent",level=1)
    add_paragraph(doc,"The active implementation is organised under `Code/`. The principal components are `datarecon/engine.py` (matching and comparison), `datarecon/reports.py` (structured run metadata and issues), `datarecon/exports.py` (JSON/CSV output), and `app.py` (Streamlit UI). A CSV validation component from the migrated SchemaGuard code is reused and identified in `Code/src/schemaguard/REUSE_NOTICE.md`; old schema comparator/extractor code and old schema-drift test results are archived separately.")
    add_paragraph(doc,"The project's prior development workflow designated DSH with DeepSeek V4.1 Flash as the primary coding environment and OpenCode as a read-only reviewer. During this package build, GPT-6 also assisted with source-code corrections, tests, benchmark scripts, and documentation. The supplied archive did not contain complete original DSH conversation screenshots or a usable standard Git history, so this report does not attribute the current package-build edits to DSH. Exact tool attribution must be reviewed by the student before submission.")

    doc.add_heading("6. Evidence of Effect",level=1)
    add_paragraph(doc,"The packaged formal benchmark contains 60 synthetic CSV pairs across ten scenario categories, six cases per category, with 624 records in each source overall. Ground Truth is written from the scenario-construction specification rather than from DataRecon predictions; a separate checker validates keys, field differences, duplicate groups, missing keys, row references, and exactly-once row coverage. The synthetic dataset is controlled and reproducible, but it is not an externally collected or human-annotated production dataset.")
    add_paragraph(doc,"The programmatic baseline is a direct Pandas outer merge using the same selected keys, compared fields, and configured text normalisation. It does not add DataRecon's duplicate- or blank-key quarantine. A manual spreadsheet baseline was not performed.")
    add_table(doc,["Metric", "DataRecon", "Pandas outer-merge"],[
        ["Pair matching Precision / Recall / F1", "1.000 / 1.000 / 1.000", "0.915 / 1.000 / 0.956"],
        ["Discrepancy pair Precision / Recall / F1", "1.000 / 1.000 / 1.000", "0.143 / 1.000 / 0.250"],
        ["Duplicate-group F1 (A / B)", "1.000 / 1.000", "0.000 / 0.000"],
        ["Missing-key F1 (A / B)", "1.000 / 1.000", "0.000 / 0.000"],
        ["Ambiguous-counterpart F1 (A / B)", "1.000 / 1.000", "0.000 / 0.000"],
        ["False automatic match rate", "0.000", "0.085"],
        ["Exact case accuracy", "60/60 (1.000)", "36/60 (0.600)"],
    ],widths=[2.65,1.9,1.9],size=7.8)
    doc.add_picture(str(FIGURES/"benchmark_comparison.png"),width=Inches(5.9))
    add_caption(doc,"Figure 2. Pair-level F1 and exact case accuracy on the 60-case synthetic benchmark.")
    add_paragraph(doc,"On the constructed benchmark, the direct outer-merge baseline emitted 54 false automatic record pairs, yielding an 8.49% false automatic match rate and 60% exact-case accuracy. DataRecon matched the scenario Ground Truth exactly on all 60 cases because it quarantines duplicated and missing keys and reports ambiguous counterparts. These results demonstrate conformance to the declared test scenarios; they do not prove universal superiority or performance on unseen real-world records.")
    add_paragraph(doc,"Performance was measured in memory, excluding CSV disk I/O, after one warm-up and with ten measured repetitions. Median times for DataRecon were 8.02 ms at 1,000 Source A rows, 94.63 ms at 10,000 rows, and 800.60 ms at 50,000 rows. The Pandas baseline medians were 14.37 ms, 100.47 ms, and 598.15 ms respectively. DataRecon was similar at 10,000 rows and slower at 50,000 rows in this environment; the additional classification/report detail has a processing cost. Measurements are environment-specific and no memory profile or real-user validation was performed.")

    doc.add_heading("7. Human Decisions",level=1)
    add_paragraph(doc,"The package-build review recorded three GPT-6-assisted implementation defects: (1) stale record-conversion helper references after an engine refactor, (2) inconsistent canonicalization of expected keys in the normalization benchmark case, and (3) a Streamlit upload adapter passing bytes to a file-like validator. The first two were corrected and covered by current tests/checkers; the upload adapter was corrected before browser execution, which remains pending. A fourth baseline-normalization issue was caught before the final formal benchmark and is documented separately as a methodology correction, not counted as a functional error.")
    add_paragraph(doc,"These are not represented as DSH-originated errors. The supplied archive did not include the original DSH conversation screenshots. Authentic screenshots of the relevant conversations and the student's own decision process must be added before submission. If the course requires errors from a particular Coding Agent, the student must collect that agent's genuine errors rather than substituting these GPT-6 package-build cases.",color=RED)
    add_bullets(doc,[
        "DE-01: stale helper reference discovered during test-driven refactor verification; correction uses precomputed record dictionaries and adds row/accounting regression tests.",
        "DE-02: normalization-case Ground Truth mismatch caught by the independent dataset checker; correction canonicalises every expected key in the case.",
        "DE-03: validator input-contract mismatch found before browser execution; correction wraps uploaded bytes in `io.BytesIO`; live UI verification remains pending.",
    ],size=8.8)

    doc.add_heading("8. Summary and Limitations",level=1)
    add_paragraph(doc,"DataRecon Lite provides a deterministic CSV reconciliation prototype that exposes unique matches, field discrepancies, one-sided records, duplicate keys, missing keys, and ambiguous counterparts. Its controlled 60-case benchmark shows that explicit duplicate/missing-key quarantine prevents false automatic pairs produced by a direct outer merge on the tested scenarios. The prototype also provides structured run reports and export files.")
    add_paragraph(doc,"The main limitations are synthetic-only data, no real-user or production validation, no manual spreadsheet baseline, no fuzzy/entity-resolution function, no memory profiling, and browser testing not yet executed in the package-build environment. DataRecon is also a material change from the original SchemaGuard Lite Proposal 2.0. Until the instructor/TA approves the scope change and the student completes the missing screenshots, live demo, contribution records, and local full-environment verification, this document remains a draft rather than a final course submission.")

    doc.add_heading("References",level=1)
    refs=[
        "Bodapati, C., & Gunasekar, N. V. (2010). Detecting duplicate records (U.S. Patent Application Publication No. US20100005048A1). U.S. Patent and Trademark Office. https://patents.google.com/patent/US20100005048A1/en",
        "Christen, P. (2012). Data matching: Concepts and techniques for record linkage, entity resolution, and duplicate detection. Springer. https://doi.org/10.1007/978-3-642-31164-2",
        "Elmagarmid, A. K., Ipeirotis, P. G., & Verykios, V. S. (2007). Duplicate record detection: A survey. IEEE Transactions on Knowledge and Data Engineering, 19(1), 1–16. https://doi.org/10.1109/TKDE.2007.250581",
        "Fellegi, I. P., & Sunter, A. B. (1969). A theory for record linkage. Journal of the American Statistical Association, 64(328), 1183–1210. https://doi.org/10.1080/01621459.1969.10501049",
        "Godeby, F., Hahn, W., & Tasker, J. (2005). System and method for data reconciliation (U.S. Patent Application Publication No. US20050055324A1). U.S. Patent and Trademark Office. https://patents.google.com/patent/US20050055324A1/en",
        "Goutam Adwant. (n.d.). SchemaGlow [Computer software]. GitHub. https://github.com/goutamadwant/schemaglow",
        "Kumar, N., Jadhav, S., & Bindra, S. P. S. (2020). System and method for data reconciliation (U.S. Patent Application Publication No. US20200401569A1). U.S. Patent and Trademark Office. https://patents.google.com/patent/US20200401569A1/en",
        "OpenRefine. (n.d.). Reconciling. https://openrefine.org/docs/manual/reconciling",
        "Pandas Development Team. (n.d.). pandas.merge. pandas documentation. https://pandas.pydata.org/docs/reference/api/pandas.merge.html",
        "Simon Willison. (n.d.). csv-diff [Computer software]. GitHub. https://github.com/simonw/csv-diff",
        "Thomas, S. J., & Chowdhury, M. M. H. (2018). Entity resolution incorporating data from various data sources which uses tokens and normalizes records (U.S. Patent Application Publication No. US20180197113A1). U.S. Patent and Trademark Office. https://patents.google.com/patent/US20180197113A1/en",
    ]
    for ref in refs:
        p=doc.add_paragraph()
        p.paragraph_format.left_indent=Inches(0.25); p.paragraph_format.first_line_indent=Inches(-0.25); p.paragraph_format.space_after=Pt(2)
        r=p.add_run(ref); r.font.name="Arial"; r.font.size=Pt(7.6)
    add_paragraph(doc,"Draft note: references and patent details should be checked against official USPTO records before submission. The report uses the official course structure but requires the student to complete group metadata, approval, screenshots and live-demo evidence.",italic=True,size=8,color=RED)
    out=REPORT/"DataRecon_Lite_Group_Report_DRAFT.docx"; doc.save(out); return out


def build_individual_starter():
    doc=Document(); format_doc(doc,font_size=10,margins=(0.7,0.7,0.8,0.8))
    p=doc.add_paragraph(style="Title"); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.add_run("DataRecon Lite — Individual Final Report Starter")
    add_paragraph(doc,"DRAFT ONLY — NOT A FINAL INDIVIDUAL SUBMISSION",alignment=WD_ALIGN_PARAGRAPH.CENTER,color=RED)
    add_table(doc,["Field","Complete before submission"],[
        ["Student name / ID","[Your actual name and student ID]"],
        ["Group number / Section","[Actual course information]"],
        ["Individual research question","Proposed below; confirm with instructor/TA and ensure it is distinct from the group report]"],
    ],widths=[2.1,4.5],size=8.8)
    doc.add_heading("Proposed individual research question",level=1)
    add_paragraph(doc,"How does explicit duplicate-key and missing-key quarantine affect false automatic matches compared with a direct Pandas outer merge on a controlled CSV reconciliation benchmark?")
    add_paragraph(doc,"This question is a proposed individual focus. It is related to the group project but focuses narrowly on the effect of ambiguity handling. Confirm that this satisfies the Individual Report's requirement for a personal research question and new individual evidence.")
    doc.add_heading("1. Introduction",level=1)
    add_paragraph(doc,"Explain the specific record-matching ambiguity being studied, why a false automatic match is harmful, and how the individual question differs from the Group Report's wider system question. Do not describe the synthetic order examples as real customer data.")
    doc.add_heading("2. Related work and method",level=1)
    add_paragraph(doc,"Use the verified record-linkage and duplicate-detection literature. Define the exact comparison: DataRecon's ambiguity-aware path versus the direct Pandas outer-merge baseline. Explain data generation, Ground Truth, normalization settings, and the false automatic match rate formula.")
    doc.add_heading("3. Technical implementation and experiment design",level=1)
    add_paragraph(doc,"Identify the code and tests personally reviewed or modified by the student. Distinguish the AI assistant's implementation from the student's design, acceptance, and validation decisions. Include exact software versions, dataset hash, case selection, and reproduction commands.")
    doc.add_heading("4. Results and analysis",level=1)
    add_paragraph(doc,"The packaged group benchmark reports a 0.00 false automatic match rate for DataRecon and approximately 8.49% for the direct Pandas outer-merge baseline on 60 synthetic cases. This is group benchmark evidence, not automatically a new individual experiment. For a final individual report, add a separately defined holdout or ablation experiment if required by the course.")
    if (FIGURES/"benchmark_comparison.png").exists():
        doc.add_picture(str(FIGURES/"benchmark_comparison.png"),width=Inches(5.9)); add_caption(doc,"Figure. Group benchmark context; replace/add an individual-study figure if the course requires new individual evidence.")
    doc.add_heading("5. Discussion and limitations",level=1)
    add_paragraph(doc,"Discuss the fact that a synthetic benchmark can verify rule conformance but cannot establish real-world error rates. Explain the baseline's known duplicate/null behaviour and the impact of dataset construction. Add limitations from any additional experiment conducted by the student.")
    doc.add_heading("6. Conclusion",level=1)
    add_paragraph(doc,"Summarise the answer to the individual question using only the actual evidence. Do not claim an individual contribution that was performed by an AI assistant or another group member.")
    doc.add_heading("Attribution and AI assistance",level=1)
    add_paragraph(doc,"Complete this section truthfully. List the actual models/tools used, their roles, and what the student personally decided, implemented, tested, or verified. The current package-build session included GPT-6-assisted code/test/document changes; the earlier workflow designated DSH / DeepSeek V4.1 Flash for development and OpenCode / GLM-5.3-Flash Free for read-only review. Confirm the actual work history before submitting.")
    add_paragraph(doc,"This is a starter built from the official Individual Report structure, not a final 10-page report. Add personal research evidence, verify attribution, complete every placeholder, and follow the official Individual Report Guide.",color=RED,size=8.5)
    out=REPORT/"Individual_Report_Starter.docx"; doc.save(out); return out


def build_speaker_notes():
    notes=[
        ("Slide 1 — Title (0:30)","Introduce DataRecon Lite as a CSV record-reconciliation prototype. State that the current package is a working draft pending confirmation of the scope change from SchemaGuard Lite."),
        ("Slide 2 — Problem (1:00)","Explain two CSV exports may describe the same operational records. Manual comparison can miss discrepancies, while duplicate or blank keys make automatic pairing unsafe."),
        ("Slide 3 — Research question and objectives (1:00)","State the main question: how effectively can deterministic selected-key reconciliation identify matches, discrepancies, one-sided records, and ambiguous keys? Briefly list the objectives."),
        ("Slide 4 — Prior art (1:20)","Distinguish rule-result reconciliation, duplicate-record detection, token-based entity resolution, and database/table hash reconciliation. State that these are related technologies, not proof of novelty."),
        ("Slide 5 — System workflow (1:20)","Walk through upload, validation, configuration, normalization, key indexing, duplicate/missing isolation, unique matching, field comparison, run report, and exports."),
        ("Slide 6 — Matching policy (1:10)","Emphasise the safety policy: unique nonblank keys can be paired; duplicate groups are quarantined; unique counterparts opposite duplicates are marked ambiguous; missing keys are not paired."),
        ("Slide 7 — Implementation (1:00)","Describe the Streamlit interface, DataRecon engine, structured report layer, export layer, reused CSV validator, tests, and AI assistance. Disclose the models actually used."),
        ("Slide 8 — Dataset and Ground Truth (1:10)","Explain the 60 synthetic CSV pairs, ten scenario categories, six cases each, 624 records per source, deterministic seed, and separate Ground Truth integrity checker."),
        ("Slide 9 — Baseline and metrics (1:10)","Explain the direct Pandas outer-merge baseline, same inputs and key/compare configuration, pair Precision/Recall/F1, duplicate/missing/ambiguous detection, exact-case accuracy, false automatic match rate, and runtime."),
        ("Slide 10 — Benchmark results (1:30)","Present the measured results: DataRecon is exact on all 60 constructed cases; the direct merge baseline is exact on 36 of 60, with 54 false automatic pairs and an 8.49% false automatic match rate. Explicitly limit the claim to this synthetic benchmark."),
        ("Slide 11 — Performance (1:00)","Explain that DataRecon median in-memory times were about 8 ms, 95 ms, and 801 ms at 1k, 10k, and 50k Source A rows. The baseline was faster at 50k in this environment. This is a trade-off, not a universal performance claim."),
        ("Slide 12 — Agent errors and human decisions (1:15)","Describe the three documented AI-assisted defects and their corrections. Make clear the package-build errors were GPT-6-assisted, not verified DSH-originated errors; authentic conversation screenshots still need to be added."),
        ("Slide 13 — Limitations and status (1:00)","Mention no real-user dataset, no manual spreadsheet baseline, browser tests pending in a full environment, instructor/TA approval pending, and group metadata/contribution review outstanding."),
        ("Slide 14 — Live demo and conclusion (1:30)","Upload DEMO-001 files, select order_id, compare customer/amount/status, run the reconciliation, show the discrepant row, only-in records, duplicate group, missing keys, ambiguous counterpart, and download JSON/CSV. Conclude that the main value is safer ambiguity handling, not fuzzy matching."),
        ("Slide 15 — Q&A (0:30)","Invite questions. Keep the demo files and backup screenshots ready. Do not claim browser testing or project approval that has not occurred."),
    ]
    doc=Document(); format_doc(doc,font_size=10,margins=(0.7,0.7,0.8,0.8))
    doc.add_heading("DataRecon Lite — Speaker Notes",0)
    add_paragraph(doc,"Draft for a 15-minute presentation. Timing totals approximately 15 minutes; rehearse and adjust using the actual demo environment.",italic=True,color=RED)
    for title,body in notes:
        doc.add_heading(title,level=1); add_paragraph(doc,body)
    out=PRESENTATION/"Speaker_Notes.docx"; doc.save(out); return out


def build_demo_checklist():
    text='''# DataRecon Lite — Live Demo Checklist\n\n## Before presenting\n- [ ] Install `Code/requirements.txt` in a clean Python environment.\n- [ ] Run `bash Code/check.sh` and retain the real output.\n- [ ] Open `Dataset/DataRecon_Example/DEMO-001/source_a.csv` and `source_b.csv`.\n- [ ] Start `streamlit run Code/app.py`.\n- [ ] Verify the browser opens at the DataRecon Lite page.\n- [ ] Keep the final JSON and CSV export path ready.\n- [ ] Prepare a backup recording/screenshots only from a real successful run.\n\n## Demo sequence\n1. Upload Source A and Source B.\n2. Select `order_id` as the key.\n3. Keep `customer`, `amount`, and `status` as comparison fields.\n4. Run reconciliation.\n5. Show two matched records: one identical and one discrepant.\n6. Show one record only in A and one only in B.\n7. Show the duplicate `O-004` group in A.\n8. Show the blank key rows in both sources.\n9. Show the unique counterpart in B blocked by the duplicate key in A.\n10. Download JSON, result CSV, and issues CSV.\n\n## Expected DEMO-001 summary\n- Matched: 2\n- Identical: 1\n- Discrepant: 1\n- Only in A: 1\n- Only in B: 1\n- Duplicate key rows in A: 2\n- Missing key rows: 1 in A and 1 in B\n- Ambiguous counterpart rows in B: 1\n\n## Backup plan\nIf the live demo fails, explain the failure honestly and show only screenshots or exported files captured from an earlier real successful run. Do not present a mockup or generated image as a live-system screenshot.\n'''
    p=PRESENTATION/"DEMO_CHECKLIST.md"; p.write_text(text,encoding='utf-8'); return p


def build_ppt():
    prs=Presentation(); prs.slide_width=PptInches(13.333); prs.slide_height=PptInches(7.5)
    blank=prs.slide_layouts[6]
    def bg(slide, color="F7F9FB"):
        fill=slide.background.fill; fill.solid(); fill.fore_color.rgb=PPTColor.from_string(color)
    def textbox(slide,x,y,w,h,text,size=20,color=NAVY,bold=False,align=PP_ALIGN.LEFT):
        shape=slide.shapes.add_textbox(PptInches(x),PptInches(y),PptInches(w),PptInches(h))
        tf=shape.text_frame; tf.clear(); tf.word_wrap=True
        p=tf.paragraphs[0]; p.alignment=align
        r=p.add_run(); r.text=text; r.font.name="Aptos"; r.font.size=PptPt(size); r.font.bold=bold; r.font.color.rgb=PPTColor.from_string(color)
        return shape
    def footer(slide,n):
        textbox(slide,.35,7.15,8,.2,"DataRecon Lite · CDT501 · Draft / scope approval pending",size=8,color=GREY)
        textbox(slide,12.4,7.12,.5,.22,str(n),size=8,color=GREY,align=PP_ALIGN.RIGHT)
    def title(slide,heading,sub=None):
        textbox(slide,.55,.35,12.2,.55,heading,size=27,color=NAVY,bold=True)
        if sub: textbox(slide,.58,.98,12.1,.35,sub,size=11,color=GREY)
    def bullets(slide,items,x=.85,y=1.55,w=11.6,h=5.1,size=18):
        shape=slide.shapes.add_textbox(PptInches(x),PptInches(y),PptInches(w),PptInches(h))
        tf=shape.text_frame; tf.clear(); tf.word_wrap=True
        for idx,item in enumerate(items):
            p=tf.paragraphs[0] if idx==0 else tf.add_paragraph()
            p.text=item; p.level=0; p.font.name="Aptos"; p.font.size=PptPt(size); p.font.color.rgb=PPTColor.from_string("253746"); p.space_after=PptPt(12)
        return shape
    def add_image(slide,path,x,y,w,h=None):
        if h is None: slide.shapes.add_picture(str(path),PptInches(x),PptInches(y),width=PptInches(w))
        else: slide.shapes.add_picture(str(path),PptInches(x),PptInches(y),width=PptInches(w),height=PptInches(h))
    # 1
    s=prs.slides.add_slide(blank); bg(s,"F1F5F8")
    textbox(s,.8,1.2,11.7,.4,"CDT501 GROUP PROJECT",size=14,color=TEAL,bold=True)
    textbox(s,.8,2.0,11.8,1.0,"DataRecon Lite",size=42,color=NAVY,bold=True)
    textbox(s,.85,3.0,11.3,.7,"CSV Record Reconciliation and Comparison Tool",size=23,color=BLUE)
    textbox(s,.85,4.3,11.2,.7,"DRAFT · Scope replacement approval pending",size=15,color=RED,bold=True)
    textbox(s,.85,5.4,11.2,.8,"Group number / section / members: complete with actual course information",size=13,color=GREY)
    footer(s,1)
    #2
    s=prs.slides.add_slide(blank); bg(s); title(s,"1. The reconciliation problem","Two CSV exports can describe the same records but disagree in structure or content.")
    bullets(s,["Analysts need to identify corresponding records across two sources.","Matched records may still contain field-level discrepancies.","Some records exist only in Source A or Source B.","Duplicate and blank keys make automatic pairing unsafe.","A plain join can produce many-to-many pairings or match null keys."],size=19); footer(s,2)
    #3
    s=prs.slides.add_slide(blank); bg(s); title(s,"2. Research question and objectives")
    textbox(s,.85,1.45,11.6,1.1,"RQ: How effectively can deterministic key-based reconciliation identify matches, discrepancies, one-sided records, and ambiguous keys between two CSV sources?",size=20,color=NAVY,bold=True)
    bullets(s,["Build a local CSV reconciliation prototype.","Expose duplicate, missing, and ambiguous key outcomes.","Evaluate against a direct Pandas outer-merge baseline.","Measure accuracy and processing time on controlled synthetic cases."],y=3.1,size=17); footer(s,3)
    #4 prior art
    s=prs.slides.add_slide(blank); bg(s); title(s,"3. Prior art: related, but different technical units")
    add_table_data=[
        ["Rule-result reconciliation", "US20050055324A1 / US7289974B2"],
        ["Duplicate-record detection", "US20100005048A1 / US8838549B2"],
        ["Token-based entity resolution", "US20180197113A1 / US11379754B2"],
        ["Database/table hash reconciliation", "US20200401569A1 / US11573943B2"],
    ]
    # Build a native PowerPoint table.
    sh=s.shapes.add_table(len(add_table_data)+1,2,PptInches(.8),PptInches(1.65),PptInches(11.7),PptInches(3.6))
    tbl=sh.table; tbl.columns[0].width=PptInches(4.4); tbl.columns[1].width=PptInches(7.3)
    for j,h in enumerate(["Technical focus","Patent publication / grant"]):
        c=tbl.cell(0,j); c.text=h; c.fill.solid(); c.fill.fore_color.rgb=PPTColor.from_string(NAVY)
        for p in c.text_frame.paragraphs:
            for r in p.runs: r.font.color.rgb=PPTColor(255,255,255); r.font.bold=True; r.font.size=PptPt(14)
    for i,row in enumerate(add_table_data,1):
        for j,val in enumerate(row):
            c=tbl.cell(i,j); c.text=val
            for p in c.text_frame.paragraphs:
                for r in p.runs: r.font.size=PptPt(13); r.font.color.rgb=PPTColor.from_string("253746")
    textbox(s,.9,5.65,11.5,.8,"DataRecon is a narrow local CSV tool: exact selected-key matching, explicit ambiguity, and row-level differences. This comparison is technical background, not legal advice.",size=14,color=GREY)
    footer(s,4)
    #5 workflow
    s=prs.slides.add_slide(blank); bg(s); title(s,"4. DataRecon workflow")
    add_image(s,FIGURES/"datarecon_architecture.png",.9,1.35,11.55,5.6)
    footer(s,5)
    #6 rules
    s=prs.slides.add_slide(blank); bg(s); title(s,"5. Conservative matching policy")
    bullets(s,["Unique, nonblank key on both sides → one matched pair.","Duplicate key on either side → quarantine the duplicate group; do not auto-pair.","Unique counterpart opposite a duplicate group → AMBIGUOUS counterpart.","Blank / whitespace-only key → MISSING_KEY; never paired.","Matched pair → IDENTICAL or DISCREPANT based on selected fields.","Optional trim and case-fold rules are explicit and recorded in the run report."],size=17); footer(s,6)
    #7 architecture modules
    s=prs.slides.add_slide(blank); bg(s); title(s,"6. Implementation architecture")
    bullets(s,["Streamlit UI — upload, configuration, summary, result tabs, downloads.","CSV validator — parsing and input limits; reused from legacy validation package.","Record engine — key indexing, duplicate/missing isolation, unique matching, field comparison.","Run-report layer — Run ID, timestamp, input SHA-256, options, summary, errors/warnings.","Export layer — complete JSON run report, reconciliation CSV, issues CSV.","Tests/scripts — pytest, synthetic dataset generator, independent Ground Truth checker, benchmark runner."],size=16); footer(s,7)
    #8 data
    s=prs.slides.add_slide(blank); bg(s); title(s,"7. Dataset and Ground Truth")
    bullets(s,["60 synthetic CSV pairs across 10 scenario categories (6 cases each).","624 records in Source A and 624 in Source B across the formal set.","Categories cover exact matches, discrepancies, one-sided rows, duplicates, missing keys, composite keys, and normalization.","Ground Truth is authored from scenario construction, not DataRecon predictions.","A separate checker validates keys, field differences, duplicate groups, missing keys, row references, and exactly-once row coverage.","The benchmark is controlled and synthetic; it is not a real-user or production dataset."],size=16); footer(s,8)
    #9 baseline metrics
    s=prs.slides.add_slide(blank); bg(s); title(s,"8. Baseline and metrics")
    bullets(s,["Baseline: direct Pandas full outer merge, same input files, keys, compared fields, and configured normalization.","Baseline intentionally retains native duplicate many-to-many and null-to-null merge behavior.","Metrics: pair Precision / Recall / F1; discrepancy F1; only-in-A/B F1; duplicate/missing/ambiguous detection; exact-case accuracy.","Safety metric: False Automatic Match Rate = false predicted pairs / all predicted pairs.","Performance: in-memory milliseconds, one warm-up, ten measured runs, 1k / 10k / 50k rows."],size=16); footer(s,9)
    #10 results
    s=prs.slides.add_slide(blank); bg(s); title(s,"9. Formal benchmark results","Results apply to the packaged synthetic benchmark only.")
    add_image(s,FIGURES/"benchmark_comparison.png",.8,1.3,7.0,4.7)
    textbox(s,8.1,1.7,4.4,.65,"DataRecon",size=23,color=TEAL,bold=True)
    textbox(s,8.1,2.35,4.4,.45,"60 / 60 exact cases",size=18,color=NAVY,bold=True)
    textbox(s,8.1,3.2,4.4,.65,"Pandas outer-merge",size=20,color=BLUE,bold=True)
    textbox(s,8.1,3.85,4.4,.45,"36 / 60 exact cases",size=18,color=NAVY,bold=True)
    textbox(s,8.1,4.7,4.4,1.0,"54 false automatic pairs in the baseline; FAMR 8.49%.",size=16,color=GREY)
    textbox(s,.9,6.2,11.4,.5,"The 100% DataRecon exact-case score reflects conformance to controlled scenario labels, not universal or real-world accuracy.",size=13,color=RED)
    footer(s,10)
    #11 performance
    s=prs.slides.add_slide(blank); bg(s); title(s,"10. Performance results","Median in-memory runtime; one warm-up excluded, ten measured runs.")
    add_image(s,FIGURES/"performance_comparison.png",.8,1.3,8.0,4.9)
    textbox(s,9.0,1.8,3.7,.55,"At 50k rows",size=19,color=NAVY,bold=True)
    textbox(s,9.0,2.45,3.7,1.2,"DataRecon: 800.60 ms\nPandas: 598.15 ms",size=17,color=GREY)
    textbox(s,9.0,4.0,3.7,1.1,"Trade-off: richer duplicate, missing-key and ambiguity output adds processing work.",size=15,color=RED)
    footer(s,11)
    #12 agent errors
    s=prs.slides.add_slide(blank); bg(s); title(s,"11. AI-assisted defects and human review")
    bullets(s,["DE-01: stale helper references after an engine refactor; corrected and covered by row/accounting tests.","DE-02: normalization-case Ground Truth key labels were inconsistent; corrected and validated by a separate checker.","DE-03: upload adapter passed bytes instead of a file-like object; corrected with io.BytesIO; browser verification is pending.","These package-build defects were GPT-6-assisted, not verified as DSH-originated. Original conversation screenshots must be added.","Student must document their own review and acceptance decisions; do not claim work not personally performed."],size=15); footer(s,12)
    #13 limitations
    s=prs.slides.add_slide(blank); bg(s); title(s,"12. Limitations and submission gates")
    bullets(s,["Synthetic data only; no production customer data or real-user study.","No manual spreadsheet baseline.","Browser UI tests and screenshots still need to be run in a full Streamlit/Playwright environment.","DataRecon replaces the SchemaGuard topic only if the instructor/TA approves the scope change.","Group metadata, contribution review, individual report evidence, and authentic Agent screenshots remain to be completed."],size=16); footer(s,13)
    #14 demo
    s=prs.slides.add_slide(blank); bg(s); title(s,"13. Live demo plan")
    bullets(s,["Upload DEMO-001 Source A and Source B.","Select order_id as the key; compare customer, amount, and status.","Run reconciliation: show 1 identical and 1 discrepant matched record.","Show only-in-A, only-in-B, duplicate O-004, missing keys, and the ambiguous Source B counterpart.","Download JSON run report, reconciliation CSV, and issues CSV."],size=17)
    textbox(s,.9,5.9,11.2,.5,"Demo must be rehearsed on the presentation machine; save only authentic screenshots/recordings.",size=14,color=RED)
    footer(s,14)
    #15 conclusion
    s=prs.slides.add_slide(blank); bg(s,"F1F5F8")
    textbox(s,.8,1.0,11.7,.6,"Conclusion",size=29,color=NAVY,bold=True)
    textbox(s,.9,2.0,11.4,1.2,"DataRecon Lite makes record-level CSV comparison more explicit by separating unique matches from duplicate, missing, and ambiguous keys.",size=22,color=BLUE,bold=True)
    textbox(s,.9,4.0,11.0,1.0,"The next evidence step is to validate the interface in a full local environment and confirm the revised project scope with the instructor/TA.",size=17,color=GREY)
    textbox(s,.9,5.6,10,.5,"Thank you · Questions",size=20,color=TEAL,bold=True)
    footer(s,15)
    out=PRESENTATION/"DataRecon_Lite_Presentation_DRAFT.pptx"; prs.save(out); return out

if __name__ == "__main__":
    print(build_scope_request())
    print(build_proposal_draft())
    print(build_group_report())
    print(build_individual_starter())
    print(build_speaker_notes())
    print(build_demo_checklist())
    print(build_ppt())
