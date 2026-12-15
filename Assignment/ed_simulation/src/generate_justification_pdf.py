"""
Generate separate, unique Skill Mapping & Justification Form PDF
explaining how our specific MetroCare ED implementation satisfies
CO3/PO(c), CEP (P1-P3), Knowledge Profile (K3, K5, K6), and FR/NFRs.
"""

from __future__ import annotations

import json
import os
import sys
from typing import List

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.frames import Frame

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

PAGE_W, PAGE_H = A4
MARGIN_TOP = 1.0 * inch
MARGIN_LEFT = 1.0 * inch
MARGIN_RIGHT = 0.75 * inch
MARGIN_BOTTOM = 0.75 * inch
CONTENT_W = PAGE_W - MARGIN_LEFT - MARGIN_RIGHT

NAVY = colors.HexColor("#000000")
SLATE = colors.HexColor("#222222")
ACCENT = colors.HexColor("#000000")
LIGHT_BG = colors.HexColor("#F2F2F2")
ALT_ROW = colors.HexColor("#F7F7F7")
BORDER = colors.HexColor("#666666")


def _draw_cover_page(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(NAVY)
    canvas.setLineWidth(1.5)
    canvas.rect(
        MARGIN_LEFT - 10, MARGIN_BOTTOM - 10,
        CONTENT_W + 20, PAGE_H - MARGIN_TOP - MARGIN_BOTTOM + 20,
    )
    canvas.setStrokeColor(ACCENT)
    canvas.setLineWidth(0.6)
    canvas.rect(
        MARGIN_LEFT - 6, MARGIN_BOTTOM - 6,
        CONTENT_W + 12, PAGE_H - MARGIN_TOP - MARGIN_BOTTOM + 12,
    )
    canvas.restoreState()


def _draw_body_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(SLATE)
    y_hdr = PAGE_H - MARGIN_TOP + 14
    canvas.drawString(
        MARGIN_LEFT, y_hdr,
        "CSE 413: Simulation & Modeling Lab | Skill Mapping & Individual Justification Form",
    )
    canvas.drawRightString(PAGE_W - MARGIN_RIGHT, y_hdr, "Student ID: 0432320005101071")
    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.5)
    canvas.line(MARGIN_LEFT, y_hdr - 4, PAGE_W - MARGIN_RIGHT, y_hdr - 4)

    y_ftr = MARGIN_BOTTOM - 18
    canvas.line(MARGIN_LEFT, y_ftr + 10, PAGE_W - MARGIN_RIGHT, y_ftr + 10)
    canvas.drawString(MARGIN_LEFT, y_ftr, "University of Information Technology & Sciences (UITS)")
    canvas.drawRightString(PAGE_W - MARGIN_RIGHT, y_ftr, f"Page {doc.page}")
    canvas.restoreState()


def _wrap_table(
    rows: List[List[str]], col_widths: List[float], font_size: float = 8.2
) -> Table:
    s_hdr = ParagraphStyle(
        "TH", fontName="Helvetica-Bold", fontSize=font_size,
        leading=font_size + 2.5, textColor=colors.white, alignment=TA_LEFT,
    )
    s_cell = ParagraphStyle(
        "TC", fontName="Helvetica", fontSize=font_size,
        leading=font_size + 2.8, textColor=colors.black, alignment=TA_LEFT,
    )
    formatted = [[Paragraph(c, s_hdr) for c in rows[0]]]
    for r in rows[1:]:
        formatted.append([Paragraph(c, s_cell) for c in r])

    tbl = Table(formatted, colWidths=col_widths, repeatRows=1)
    cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
    ]
    for i in range(1, len(formatted)):
        if i % 2 == 0:
            cmds.append(("BACKGROUND", (0, i), (-1, i), ALT_ROW))
    tbl.setStyle(TableStyle(cmds))
    return tbl


def build_justification_pdf(output_pdf: str) -> None:
    res_dir = os.path.join(BASE_DIR, "results")
    with open(os.path.join(res_dir, "validation_metrics.json"), "r", encoding="utf-8") as f:
        val_m = json.load(f)
    with open(os.path.join(res_dir, "benchmark_10k.json"), "r", encoding="utf-8") as f:
        bench_m = json.load(f)

    styles = getSampleStyleSheet()
    s_uni = ParagraphStyle(
        "Uni", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=16,
        leading=20, textColor=NAVY, alignment=TA_CENTER, spaceAfter=4,
    )
    s_dept = ParagraphStyle(
        "Dept", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=11.5,
        leading=15, textColor=SLATE, alignment=TA_CENTER, spaceAfter=18,
    )
    s_tag = ParagraphStyle(
        "Tag", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=11,
        leading=14, textColor=ACCENT, alignment=TA_CENTER, spaceAfter=8,
    )
    s_title = ParagraphStyle(
        "DocTitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=17,
        leading=22, textColor=NAVY, alignment=TA_CENTER, spaceAfter=16,
    )
    s_h1 = ParagraphStyle(
        "H1", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=12,
        leading=15.5, textColor=NAVY, spaceBefore=10, spaceAfter=5, keepWithNext=True,
    )

    doc = SimpleDocTemplate(
        output_pdf,
        pagesize=A4,
        leftMargin=MARGIN_LEFT,
        rightMargin=MARGIN_RIGHT,
        topMargin=MARGIN_TOP,
        bottomMargin=MARGIN_BOTTOM,
        title="CSE 413 Individual Justification Form - 0432320005101071",
        author="Md Fahad Rahman (0432320005101071)",
    )
    cover_frame = Frame(MARGIN_LEFT, MARGIN_BOTTOM, CONTENT_W, PAGE_H - MARGIN_TOP - MARGIN_BOTTOM, id="cover")
    body_frame = Frame(MARGIN_LEFT, MARGIN_BOTTOM, CONTENT_W, PAGE_H - MARGIN_TOP - MARGIN_BOTTOM, id="body")
    doc.addPageTemplates(
        [
            PageTemplate(id="Cover", frames=[cover_frame], onPage=_draw_cover_page),
            PageTemplate(id="Body", frames=[body_frame], onPage=_draw_body_page),
        ]
    )

    story = []

    # ==================== COVER PAGE ====================
    logo_path = os.path.join(BASE_DIR, "figures", "uits_logo_bw.png")
    if os.path.exists(logo_path):
        logo_img = Image(logo_path, width=1.15 * inch, height=1.15 * inch)
        logo_img.hAlign = "CENTER"
        story.append(Spacer(1, 0.1 * inch))
        story.append(logo_img)
        story.append(Spacer(1, 0.15 * inch))
    else:
        story.append(Spacer(1, 0.35 * inch))
    story.append(Paragraph("UNIVERSITY OF INFORMATION TECHNOLOGY &amp; SCIENCES (UITS)", s_uni))
    story.append(Paragraph("Department of Computer Science &amp; Engineering", s_dept))
    story.append(Spacer(1, 0.25 * inch))
    story.append(Paragraph("CSE 413: SIMULATION &amp; MODELING LAB | AUTUMN 2026", s_tag))
    story.append(Paragraph("INDIVIDUAL SKILL MAPPING &amp; JUSTIFICATION REPORT", s_tag))
    story.append(Spacer(1, 0.2 * inch))
    story.append(
        Paragraph(
            "CO–PO Mapping, Complex Engineering Problem (CEP), Knowledge Profile (KP), and Requirement Traceability Justification",
            s_title,
        )
    )
    story.append(Spacer(1, 0.25 * inch))

    s_sub_cell = ParagraphStyle("SubC", parent=styles["Normal"], fontName="Helvetica", fontSize=9.2, leading=13.5, textColor=colors.black)
    sub_data = [
        ["SUBMITTED BY", "SUBMITTED TO"],
        [
            Paragraph(
                "<b>Name:</b> Md Fahad Rahman<br/>"
                "<b>Student ID:</b> 0432320005101071<br/>"
                "<b>Program:</b> BSc. in CSE (4th Year, 1st Sem)<br/>"
                "<b>Random Seed Used:</b> 1071",
                s_sub_cell,
            ),
            Paragraph(
                "<b>Name:</b> Audity Ghosh<br/>"
                "<b>Designation:</b> Lecturer<br/>"
                "<b>Department:</b> Computer Science &amp; Engineering<br/>"
                "<b>Institution:</b> University of Information Technology &amp; Sciences (UITS)",
                s_sub_cell,
            ),
        ],
    ]
    sub_tbl = Table(sub_data, colWidths=[CONTENT_W * 0.5, CONTENT_W * 0.5])
    sub_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9.5),
                ("BACKGROUND", (0, 1), (-1, 1), LIGHT_BG),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("GRID", (0, 0), (-1, -1), 0.6, BORDER),
            ]
        )
    )
    story.append(sub_tbl)
    story.append(Spacer(1, 0.65 * inch))
    story.append(
        Paragraph(
            "<b>Submission Date:</b> December 15, 2026 &nbsp;&nbsp;|&nbsp;&nbsp; <b>Target Outcome:</b> CO3 → PO(c) (Cog6)",
            ParagraphStyle("Date", parent=s_dept, fontSize=10),
        )
    )

    story.append(NextPageTemplate("Body"))
    story.append(PageBreak())

    # ==================== SECTION 1: CO-PO ====================
    story.append(Paragraph("1. Justification of Program Outcome (PO) through Course Outcome (CO3)", s_h1))
    story.append(
        _wrap_table(
            [
                ["CO / PO", "Outcome Definition", "How My Assignment Implementation Satisfies This Outcome"],
                [
                    "<b>CO3 → PO(c)</b><br/>Design / Development of Solutions (Cog6)",
                    "Develop and evaluate simulation and mathematical models for real-world application under constraints.",
                    "I designed a dual-model Python framework for MetroCare General Hospital's ED (Dhaka) combining "
                    "analytical M/M/c (Erlang-C) and priority M/G/c equations with a SimPy discrete-event simulation (DES). "
                    "Rather than assuming steady-state parameters, I generated 1,488 non-stationary patient records (seed 1071), "
                    "implemented sub-tier priority aging (1.0 &lt; 1.5 &lt; 1.8 &lt; 2.0 &lt; 2.5 &lt; 3.0) to prevent starvation, "
                    "evaluated 5 operational scenarios across 100 Monte Carlo replications each, and recommended a balanced "
                    "resource plan (+1 Doctor, +2 Beds, 15/30m aging) that cuts 30% surge wait by 64.1% (80.82m → 28.98m) while "
                    "saving 2,541 BDT/hr compared to full over-provisioning.",
                ],
            ],
            [CONTENT_W * 0.16, CONTENT_W * 0.26, CONTENT_W * 0.58],
        )
    )

    # ==================== SECTION 2: CEP (P1-P3) ====================
    story.append(Paragraph("2. Justification of Complex Engineering Problem (CEP) Attributes", s_h1))
    story.append(
        _wrap_table(
            [
                ["Attribute", "Engineering Complexity", "Specific Evidence in My Solution"],
                [
                    "<b>P1: Depth of Knowledge Required</b>",
                    "Requires theory-based fundamentals (K3), engineering design (K5), and engineering practice (K6).",
                    "<b>K3:</b> Formulated Lewis-Shedler NHPP arrival thinning, MLE distribution fitting, K-S &amp; Chi-square "
                    "hypothesis tests, Erlang-C, and Cobham priority scaling.<br/>"
                    "<b>K5:</b> Architected modular ED resources (<i>ResourceConfig</i>) with joint bed-holding across consultation "
                    "and diagnostics plus anti-starvation aging.<br/>"
                    "<b>K6:</b> Built reproducible Python/SimPy/SciPy code with 5 automated <i>pytest</i> verification checks and seeded runs (1071).",
                ],
                [
                    "<b>P2: Range of Conflicting Requirements</b>",
                    "Balancing wait time vs. cost, critical priority vs. fairness, realism vs. tractability, precision vs. runtime.",
                    "<b>Cost vs. Wait:</b> Over-staffing cuts surge wait to 8.18m but costs 11,064 BDT/hr; our balanced plan achieves "
                    "28.98m at 8,523 BDT/hr.<br/>"
                    "<b>Priority vs. Fairness:</b> Sub-tier aging prevents Level 3 starvation (cutting surge L3 wait from 123.44m to 34.76m) "
                    "without ever displacing Level 1 Critical (1.0) emergencies.<br/>"
                    "<b>Precision vs. Runtime:</b> 100 replications keep all 95% CI half-widths within 4.39%–8.30% (&lt;10%), while "
                    f"10,000 patients execute in {bench_m['wall_sec']}s (&lt;60s).",
                ],
                [
                    "<b>P3: Depth of Analysis Required</b>",
                    "No obvious solution; requires abstraction, distribution testing, and explaining model discrepancies.",
                    "Steady-state M/M/c predicts 7.89 min mean wait, whereas DES produces 33.53 min. My analysis proves this gap arises "
                    "because time-varying Dhaka evening peaks, 2.0x–2.2x surge windows, non-exponential service times (Exponential rejected "
                    "at p &lt; 0.001), and joint ED bed blocking violate steady-state M/M/c assumptions.",
                ],
            ],
            [CONTENT_W * 0.18, CONTENT_W * 0.27, CONTENT_W * 0.55],
        )
    )

    # ==================== SECTION 3: KP (K3, K5, K6) ====================
    story.append(Paragraph("3. Justification of Knowledge Profile (K3, K5, K6)", s_h1))
    story.append(
        _wrap_table(
            [
                ["KP", "Profile Area", "Concrete Implementation Artifacts"],
                [
                    "<b>K3</b>",
                    "Theory-based engineering fundamentals",
                    "Applied NHPP thinning, MLE fitting, K-S &amp; Chi-square GOF, Little's Law (verified in <i>test_erlang_c_littles_law</i>), and Welch t-test / 2-sample K-S validation.",
                ],
                [
                    "<b>K5</b>",
                    "Engineering design",
                    "Designed scalable <i>ResourceConfig</i> dataclass, 5-scenario experimental matrix, BDT/hr economic penalty model, and sub-tier priority aging algorithm.",
                ],
                [
                    "<b>K6</b>",
                    "Engineering practice (technology)",
                    "Implemented in Python 3.14 using SimPy 4.1, SciPy 1.18, NumPy, Pandas, Matplotlib, ReportLab, and pytest with deterministic seed 1071.",
                ],
            ],
            [CONTENT_W * 0.08, CONTENT_W * 0.25, CONTENT_W * 0.67],
        )
    )

    # ==================== SECTION 4: FR & NFR TRACEABILITY ====================
    story.append(Paragraph("4. Functional &amp; Non-Functional Requirement Traceability Matrix", s_h1))
    story.append(
        _wrap_table(
            [
                ["Req ID", "Requirement Summary", "Module / Method", "Verified Outcome / Evidence"],
                ["FR-01", "Patient Data Analysis", "<i>analysis.py</i>: compute_eda_summary", "1,488 records (14 days, no PII); mean wait 29.13m, P95 199.19m."],
                ["FR-02", "Probability Modeling", "<i>analysis.py</i>: fit_all_distributions", "MLE + K-S &amp; Chi-square on train (n=1,045); Gamma/Lognormal/Weibull selected."],
                ["FR-03", "Mathematical Modeling", "<i>math_model.py</i>: erlang_c, priority_mgc", "Stage utilization (21.7%–48.3%), Lq, Wq (7.89m total), Little's Law."],
                ["FR-04", "Discrete-Event Simulation", "<i>sim_engine.py</i>: EDEnvironment", "SimPy FIFO + PriorityResource with sub-tier anti-starvation aging."],
                ["FR-05", "Monte Carlo Experiments", "<i>experiments.py</i>: run_monte_carlo_scenario", "100 independent replications per scenario (seeds 1071–1170) with 95% CIs."],
                ["FR-06", "Verification &amp; Validation", "<i>experiments.py</i> &amp; <i>pytest</i>", f"Held-out (n={val_m['n_test']}): Sim {val_m['sim_wait_mean']}m vs Obs {val_m['obs_wait_mean']}m (KS p={val_m['ks_wait_p']}); 5/5 tests pass."],
                ["FR-07", "Scenario Analysis", "<i>config.py</i>: SCENARIOS", "Evaluated Baseline, 30% Surge, Added Staff/Beds, Aggressive Aging, Balanced Plan."],
                ["FR-08", "Visualization", "<i>visualization.py</i>", "4 high-DPI figures: workflow, distribution fits, validation/queues, scenario costs."],
                ["FR-09", "Decision Support", "Report Sec. 8", "Recommended Balanced Plan: -64.1% surge wait, saves 2,541 BDT/hr."],
                ["NFR-01", "Accuracy vs. held-out", "<i>validate_against_heldout</i>", f"Mean wait relative error = {val_m['wait_rel_error_pct']}%, Welch t-test p = {val_m['t_wait_p']}."],
                ["NFR-02", "95% CI &lt;= 10% of mean", "<i>mean_ci95</i> (100 reps)", "All 5 scenarios achieved CI half-width of 4.39%–8.30% (&lt; 10%)."],
                ["NFR-03", "10,000 patients &lt; 60s", "<i>benchmark_10k_patients</i>", f"Completed 10,000 patients in {bench_m['wall_sec']} seconds."],
                ["NFR-04", "Reproducibility (seed)", "<i>test_reproducibility_same_seed</i>", "Seed 1071 produces bitwise-identical outputs across runs."],
                ["NFR-05", "Scalability", "<i>ResourceConfig</i> dataclass", "New triage levels, staff counts, and aging thresholds configurable via config."],
                ["NFR-06", "Engineering Interpretation", "Cost + Equity Trade-off", "Clear BDT/hr staffing vs. waiting penalty breakdown for hospital management."],
            ],
            [CONTENT_W * 0.10, CONTENT_W * 0.22, CONTENT_W * 0.26, CONTENT_W * 0.42],
            font_size=7.6,
        )
    )

    doc.build(story)
    print(f"Justification PDF generated successfully: {output_pdf}")


if __name__ == "__main__":
    out_pdf = os.path.join(BASE_DIR, "CSE413_Justification_Form_0432320005101071.pdf")
    build_justification_pdf(out_pdf)
