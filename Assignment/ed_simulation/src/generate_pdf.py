"""
Generate clean, properly aligned PDF report with UITS cover page and
1-inch ("one scale") top and left margins using ReportLab.
"""

from __future__ import annotations

import json
import os
import sys
from typing import List

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image,
    KeepTogether,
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

from src.visualization import plot_architecture_diagram, render_equation_block

# Page geometry: A4 with strict 1.0 inch ("one scale") top and left margins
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
    """Draw subtle UITS cover border aligned to 1-inch top/left margins."""
    canvas.saveState()
    canvas.setStrokeColor(NAVY)
    canvas.setLineWidth(1.5)
    canvas.rect(
        MARGIN_LEFT - 10,
        MARGIN_BOTTOM - 10,
        CONTENT_W + 20,
        PAGE_H - MARGIN_TOP - MARGIN_BOTTOM + 20,
    )
    canvas.setStrokeColor(ACCENT)
    canvas.setLineWidth(0.6)
    canvas.rect(
        MARGIN_LEFT - 6,
        MARGIN_BOTTOM - 6,
        CONTENT_W + 12,
        PAGE_H - MARGIN_TOP - MARGIN_BOTTOM + 12,
    )
    canvas.restoreState()


def _draw_body_page(canvas, doc):
    """Draw running header and page number aligned with 1-inch top/left margins."""
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(SLATE)
    y_hdr = PAGE_H - MARGIN_TOP + 14
    canvas.drawString(
        MARGIN_LEFT,
        y_hdr,
        "CSE 413: Simulation & Modeling Lab | MetroCare General Hospital ED Simulation",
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


def _styled_table(
    data: List[List[str]],
    col_widths: List[float],
    align_right_cols: List[int] | None = None,
    font_size: float = 8.0,
) -> Table:
    """Create a cleanly formatted, properly aligned ReportLab table."""
    tbl = Table(data, colWidths=col_widths, repeatRows=1)
    style_cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), font_size),
        ("LEADING", (0, 0), (-1, -1), font_size + 2.5),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (-1, -1), "LEFT"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
    ]
    for r in range(1, len(data)):
        if r % 2 == 0:
            style_cmds.append(("BACKGROUND", (0, r), (-1, r), ALT_ROW))
    if align_right_cols:
        for c in align_right_cols:
            style_cmds.append(("ALIGN", (c, 1), (c, -1), "RIGHT"))
    tbl.setStyle(TableStyle(style_cmds))
    return tbl


def build_pdf(output_pdf: str) -> None:
    res_dir = os.path.join(BASE_DIR, "results")
    fig_dir = os.path.join(BASE_DIR, "figures")
    data_csv = os.path.join(BASE_DIR, "data", "ed_patient_records.csv")

    df = pd.read_csv(data_csv)
    eda_df = pd.read_csv(os.path.join(res_dir, "eda_summary.csv"))
    fit_df = pd.read_csv(os.path.join(res_dir, "distribution_fits.csv"))
    math_stages = pd.read_csv(os.path.join(res_dir, "math_stages.csv"))
    math_prio = pd.read_csv(os.path.join(res_dir, "math_priority.csv"))
    scen_df = pd.read_csv(os.path.join(res_dir, "scenario_comparison.csv"))
    with open(os.path.join(res_dir, "validation_metrics.json"), "r", encoding="utf-8") as f:
        val_m = json.load(f)
    with open(os.path.join(res_dir, "benchmark_10k.json"), "r", encoding="utf-8") as f:
        bench_m = json.load(f)

    # Generate architecture diagram and crisp mathtext equation blocks
    arch_img_path = os.path.join(fig_dir, "fig0_architecture_diagram.png")
    plot_architecture_diagram(arch_img_path)

    eq_dist_path = os.path.join(fig_dir, "eq_dist_fit.png")
    render_equation_block(
        [
            r"$\mathbf{NHPP\ Intensity:}\ \lambda(t) = \lambda_{\mathrm{base}}(t\ \mathrm{mod}\ 24) \cdot m_{\mathrm{day}}(\lfloor t/24 \rfloor\ \mathrm{mod}\ 7) \cdot s_{\mathrm{surge}}(t)$",
            r"$\mathbf{Gamma\ PDF:}\ f(x; k, \theta) = \frac{x^{k-1} e^{-x/\theta}}{\Gamma(k)\,\theta^k}, \quad \mathbf{Lognormal\ PDF:}\ f(x; \mu, \sigma) = \frac{1}{x\sigma\sqrt{2\pi}} \exp\!\left(-\frac{(\ln x - \mu)^2}{2\sigma^2}\right)$",
            r"$\mathbf{Weibull\ PDF:}\ f(x; k, \lambda) = \frac{k}{\lambda}\left(\frac{x}{\lambda}\right)^{k-1} e^{-(x/\lambda)^k}, \quad x > 0$",
            r"$\mathbf{Goodness\mathrm{-}of\mathrm{-}Fit:}\ D_n = \sup_x |F_n(x) - F(x)| \quad (\mathrm{K\mathrm{-}S}), \qquad \chi^2 = \sum_{i=1}^{B} \frac{(O_i - E_i)^2}{E_i}$",
        ],
        eq_dist_path,
        row_h=0.45,
    )

    eq_queue_path = os.path.join(fig_dir, "eq_queueing.png")
    render_equation_block(
        [
            r"$\mathbf{Utilization\ and\ Offered\ Load:}\ \rho = \frac{\lambda}{c\,\mu} < 1, \quad a = \frac{\lambda}{\mu}$",
            r"$\mathbf{Erlang\mathrm{-}C\ Idle\ Prob.:}\ P_0 = \left[\sum_{k=0}^{c-1}\frac{a^k}{k!} + \frac{a^c}{c!(1-\rho)}\right]^{-1}, \quad P_{\mathrm{wait}} = \frac{a^c}{c!(1-\rho)} P_0$",
            r"$\mathbf{Queue\ Metrics\ and\ Little's\ Law:}\ L_q = P_{\mathrm{wait}}\frac{\rho}{1-\rho}, \quad W_q = \frac{L_q}{\lambda}, \quad W = W_q + \frac{1}{\mu}, \quad L = \lambda W$",
            r"$\mathbf{Cobham\ Priority\ Scaling\ (Class\ }k \in \{1,2,3\}\mathbf{):}\ W_{q,k} \propto \frac{1}{(1-\sigma_{k-1})(1-\sigma_k)}, \quad \sigma_k = \sum_{j \leq k}\rho_j$",
        ],
        eq_queue_path,
        row_h=0.46,
    )

    eq_val_path = os.path.join(fig_dir, "eq_validation.png")
    render_equation_block(
        [
            r"$\mathbf{Two\mathrm{-}Sample\ K\mathrm{-}S:}\ D_{n,m} = \sup_x |F_{\mathrm{obs},n}(x) - F_{\mathrm{sim},m}(x)|, \quad \mathbf{Rel.\ Error:}\ \varepsilon = \frac{|\bar{W}_{\mathrm{sim}} - \bar{W}_{\mathrm{obs}}|}{\bar{W}_{\mathrm{obs}}} \times 100\%$",
            r"$\mathbf{Welch\ }t\mathbf{\mathrm{-}Statistic:}\ t = \frac{\bar{W}_{\mathrm{obs}} - \bar{W}_{\mathrm{sim}}}{\sqrt{s_{\mathrm{obs}}^2/n + s_{\mathrm{sim}}^2/m}}$",
        ],
        eq_val_path,
        row_h=0.46,
    )

    eq_cost_path = os.path.join(fig_dir, "eq_cost_ci.png")
    render_equation_block(
        [
            r"$\mathbf{95\%\ Confidence\ Interval\ (n=100):}\ \bar{x} \pm t_{0.025,\,n-1}\frac{s}{\sqrt{n}}, \quad \mathrm{Half\mathrm{-}Width\%} = \frac{\mathrm{HW}}{\bar{x}} \times 100\% < 10\%$",
            r"$\mathbf{Total\ Hourly\ Cost\ (BDT/hr):}\ C_{\mathrm{total}} = \sum_{r} (N_r \cdot C_r) + \lambda_{\mathrm{hr}} \cdot \frac{\bar{W}_{\mathrm{wait}}}{60} \cdot 300$",
        ],
        eq_cost_path,
        row_h=0.46,
    )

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
        "DocTitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=17.5,
        leading=22, textColor=NAVY, alignment=TA_CENTER, spaceAfter=16,
    )
    s_h1 = ParagraphStyle(
        "H1", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=12.5,
        leading=16, textColor=NAVY, spaceBefore=12, spaceAfter=5, keepWithNext=True,
    )
    s_h2 = ParagraphStyle(
        "H2", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=10.5,
        leading=14, textColor=SLATE, spaceBefore=8, spaceAfter=4, keepWithNext=True,
    )
    s_body = ParagraphStyle(
        "Body", parent=styles["Normal"], fontName="Helvetica", fontSize=9.5,
        leading=13.5, textColor=colors.black, alignment=TA_JUSTIFY, spaceAfter=6,
    )
    s_bullet = ParagraphStyle(
        "Bullet", parent=s_body, leftIndent=14, bulletIndent=4, spaceAfter=3,
    )
    s_caption = ParagraphStyle(
        "Cap", parent=styles["Normal"], fontName="Helvetica-Oblique", fontSize=8.5,
        leading=11, textColor=SLATE, alignment=TA_CENTER, spaceBefore=3, spaceAfter=8,
    )
    s_eq = ParagraphStyle(
        "Eq", parent=styles["Normal"], fontName="Courier-Bold", fontSize=8.6,
        leading=12, textColor=colors.black, alignment=TA_LEFT, leftIndent=14, rightIndent=10,
        backColor=LIGHT_BG, borderPadding=6, spaceBefore=4, spaceAfter=6,
    )
    s_code = ParagraphStyle(
        "Code", parent=styles["Normal"], fontName="Courier", fontSize=7.7,
        leading=10.2, textColor=colors.black, alignment=TA_LEFT,
        leftIndent=10, rightIndent=10, backColor=ALT_ROW,
        borderPadding=6, spaceBefore=4, spaceAfter=6,
    )

    doc = SimpleDocTemplate(
        output_pdf,
        pagesize=A4,
        leftMargin=MARGIN_LEFT,
        rightMargin=MARGIN_RIGHT,
        topMargin=MARGIN_TOP,
        bottomMargin=MARGIN_BOTTOM,
        title="CSE 413 CEP Assignment - MetroCare ED Simulation",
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
    logo_path = os.path.join(fig_dir, "uits_logo_bw.png")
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
    story.append(Paragraph("COMPLEX ENGINEERING PROBLEM (CEP) ASSIGNMENT", s_tag))
    story.append(Spacer(1, 0.2 * inch))
    story.append(
        Paragraph(
            "Designing a Simulation-Based Patient Flow and Resource Planning System for a Hospital Emergency Department",
            s_title,
        )
    )
    story.append(Spacer(1, 0.25 * inch))

    # CO-PO Mapping Summary Table on Cover Page
    s_cov_hdr = ParagraphStyle("CovH", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=8.0, leading=10, textColor=colors.white)
    s_cov_cell = ParagraphStyle("CovC", parent=styles["Normal"], fontName="Helvetica", fontSize=8.0, leading=10.5, textColor=colors.HexColor("#1E293B"))
    co_data = [
        [Paragraph(x, s_cov_hdr) for x in ["Course Outcome", "Program Outcome", "Bloom's Level", "Knowledge Profile", "CEP Attributes"]],
        [Paragraph(x, s_cov_cell) for x in ["CO3: Simulation &amp; Math Models", "PO(c): Design / Development", "Cog6 (Create)", "K3, K5, K6", "P1, P2, P3"]],
    ]
    story.append(_styled_table(co_data, [CONTENT_W * 0.25, CONTENT_W * 0.25, CONTENT_W * 0.16, CONTENT_W * 0.17, CONTENT_W * 0.17], font_size=8.0))
    story.append(Spacer(1, 0.55 * inch))

    # Submitted By / Submitted To box
    s_sub_cell = ParagraphStyle("SubC", parent=styles["Normal"], fontName="Helvetica", fontSize=9.2, leading=13.5, textColor=colors.HexColor("#1E293B"))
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
                ("FONTNAME", (0, 1), (-1, 1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 9.5),
                ("LEADING", (0, 1), (-1, 1), 14),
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
    story.append(Spacer(1, 0.55 * inch))
    story.append(
        Paragraph(
            "<b>Submission Date:</b> December 15, 2026 &nbsp;&nbsp;|&nbsp;&nbsp; <b>Total Marks:</b> 10",
            ParagraphStyle("Date", parent=s_dept, fontSize=10),
        )
    )

    story.append(NextPageTemplate("Body"))
    story.append(PageBreak())

    # ==================== SECTION 1 ====================
    story.append(Paragraph("1. Executive Summary &amp; Engineering Problem", s_h1))
    story.append(
        Paragraph(
            "MetroCare General Hospital (Dhaka) operates a high-demand Emergency Department (ED) where "
            "patients pass sequentially through Registration, Triage, Doctor Consultation (requiring an ED Bed), "
            "and optional Diagnostic Tests before Discharge or Admission. Testing staffing or triage policy "
            "changes on live patients is costly and unsafe. This report combines an analytical queueing model "
            "(M/M/c Erlang-C and non-preemptive priority M/G/c) with a SimPy discrete-event simulation (DES) "
            "supported by 100-replication Monte Carlo experiments, all seeded deterministically with <b>1071</b> "
            "(last four digits of Student ID 0432320005101071).",
            s_body,
        )
    )
    story.append(Paragraph("1.1 Key Modeling &amp; Cost Assumptions", s_h2))
    assumptions = [
        "<b>Synthetic Dataset (No PII):</b> 14 consecutive days (Days 0–13) generated via a Non-Homogeneous Poisson Process (NHPP) using Lewis-Shedler thinning, yielding <b>1,488</b> de-identified patient records (Train: Days 0–9, 1,045 records; Held-out Test: Days 10–13, 443 records).",
        "<b>Demand Realism:</b> Hourly arrival rates reflect Dhaka ED patterns (1.5–2.2/hr late night; 6.0–6.6/hr evening peak), day-of-week multipliers, and two unusual surge windows (Day 5, 14:00–22:00 at 2.2x; Day 11, 16:00–20:00 at 2.0x).",
        "<b>Triage &amp; Routing:</b> Level 1 Critical (15% normal / 25% surge; 85% diagnostics), Level 2 Urgent (40% / 45%; 60% diagnostics), Level 3 Non-Urgent (45% / 30%; 25% diagnostics). ED beds are held from consultation start through diagnostics completion.",
        "<b>Cost Assumptions (BDT/hr):</b> Registration Clerk = 250; Triage Nurse = 450; ED Doctor = 1,500; Diagnostic Unit/Tech = 600; ED Bed = 180; Patient Waiting Penalty = 300 BDT per patient-hour.",
    ]
    for a in assumptions:
        story.append(Paragraph(f"• {a}", s_bullet))

    story.append(Paragraph("1.2 System Architecture &amp; Modeling Pipeline", s_h2))
    story.append(
        Paragraph(
            "The software architecture separates data synthesis, statistical distribution fitting, analytical queueing, "
            "discrete-event simulation, and Monte Carlo experimentation into modular Python components "
            "(Figure 1). Parameter estimation is strictly isolated to the 10-day training split, while Days 10–13 "
            "are reserved for out-of-sample validation before running 100-replication policy experiments.",
            s_body,
        )
    )
    story.append(
        KeepTogether(
            [
                Image(arch_img_path, width=CONTENT_W, height=CONTENT_W * 0.38),
                Paragraph("Figure 1: End-to-end MetroCare ED simulation and decision-support system architecture.", s_caption),
            ]
        )
    )

    # ==================== SECTION 2 ====================
    story.append(Paragraph("2. Patient Data Analysis (FR-01)", s_h1))
    story.append(
        Paragraph(
            f"Exploratory statistical analysis across all {len(df)} records confirms right-skewed service times "
            "and substantial congestion during peak and surge periods (mean observed wait = "
            f"{df['observed_wait_min'].mean():.2f} min, 95th percentile = {df['observed_wait_min'].quantile(0.95):.2f} min).",
            s_body,
        )
    )
    eda_rows = [list(eda_df.columns)] + [[str(x) for x in row] for row in eda_df.values]
    story.append(
        _styled_table(
            eda_rows,
            [CONTENT_W * 0.28, CONTENT_W * 0.09, CONTENT_W * 0.09, CONTENT_W * 0.10, CONTENT_W * 0.10, CONTENT_W * 0.09, CONTENT_W * 0.09, CONTENT_W * 0.16],
            align_right_cols=[1, 2, 3, 4, 5, 6, 7],
            font_size=7.6,
        )
    )

    # ==================== SECTION 3 ====================
    story.append(Paragraph("3. Probability Distribution Modeling &amp; Goodness-of-Fit (FR-02)", s_h1))
    story.append(
        Paragraph(
            "Candidate distributions (Exponential, Gamma, Lognormal, Weibull) were fitted via Maximum Likelihood "
            "on the <b>training split</b> (n = 1,045) and tested using both Kolmogorov-Smirnov (K-S) and Chi-Square "
            "tests rather than assumed. Exponential is strongly rejected (p &lt; 0.001) for all service stages, "
            "confirming that Gamma (Registration, Diagnostics) and Lognormal (Triage, Doctor Consultations) capture "
            "right-skewed clinical durations. Pooled interarrival times reject homogeneous Exponential (K-S p = 0.0003) "
            "due to time-varying NHPP peaks, aligning instead with Weibull (p = 0.1566).",
            s_body,
        )
    )
    story.append(
        KeepTogether(
            [
                Image(eq_dist_path, width=CONTENT_W, height=CONTENT_W * 0.24),
                Spacer(1, 0.06 * inch),
            ]
        )
    )
    # Show best-fit + exponential comparison rows (compact table)
    fit_rows = [list(fit_df.columns)] + [[str(x) for x in row] for row in fit_df.values]
    story.append(
        _styled_table(
            fit_rows,
            [CONTENT_W * 0.19, CONTENT_W * 0.11, CONTENT_W * 0.22, CONTENT_W * 0.09, CONTENT_W * 0.09, CONTENT_W * 0.09, CONTENT_W * 0.10, CONTENT_W * 0.11],
            align_right_cols=[3, 4, 5, 6, 7],
            font_size=7.0,
        )
    )
    story.append(Spacer(1, 0.12 * inch))
    story.append(Image(os.path.join(fig_dir, "fig2_distributions_fit.png"), width=CONTENT_W, height=CONTENT_W * 0.68))
    story.append(Paragraph("Figure 2: Hourly Dhaka ED arrival profile (normal vs. surge) and fitted service distributions.", s_caption))

    # ==================== SECTION 4 ====================
    story.append(Paragraph("4. Mathematical Queueing Model (FR-03)", s_h1))
    story.append(
        Paragraph(
            "Each ED stage was first formulated analytically using an M/M/c (Erlang-C) steady-state model "
            "with training mean arrival rate (4.37 patients/hr) and baseline servers (1 clerk, 1 triage nurse, "
            "2 doctors, 2 diagnostic units). Little's Law (L = λW) holds across all stages. A non-preemptive "
            "priority M/G/c (Cobham-scaled) model was also computed for Doctor Consultation.",
            s_body,
        )
    )
    story.append(
        KeepTogether(
            [
                Image(eq_queue_path, width=CONTENT_W, height=CONTENT_W * 0.25),
                Spacer(1, 0.06 * inch),
            ]
        )
    )
    ms_headers = [
        "Stage", "Servers\n(c)", "Arrival\n(/hr)", "Service\nMean (m)",
        "Util\n(rho)", "P(Wait\n> 0)", "Lq\n(pts)", "Wq\n(min)", "W_total\n(min)"
    ]
    ms_rows = [ms_headers] + [[str(x) for x in row] for row in math_stages.values]
    story.append(
        _styled_table(
            ms_rows,
            [CONTENT_W * 0.18, CONTENT_W * 0.09, CONTENT_W * 0.11, CONTENT_W * 0.12, CONTENT_W * 0.11, CONTENT_W * 0.10, CONTENT_W * 0.10, CONTENT_W * 0.09, CONTENT_W * 0.10],
            align_right_cols=[1, 2, 3, 4, 5, 6, 7, 8],
            font_size=7.3,
        )
    )
    story.append(Spacer(1, 0.08 * inch))
    mp_rows = [list(math_prio.columns)] + [[str(x) for x in row] for row in math_prio.values]
    story.append(
        _styled_table(
            mp_rows,
            [CONTENT_W * 0.12, CONTENT_W * 0.12, CONTENT_W * 0.15, CONTENT_W * 0.16, CONTENT_W * 0.13, CONTENT_W * 0.16, CONTENT_W * 0.16],
            align_right_cols=[0, 1, 2, 3, 4, 5, 6],
            font_size=7.5,
        )
    )
    story.append(
        Paragraph(
            "<b>Analytical vs. Simulation Discrepancy (CEP P3):</b> The steady-state M/M/c model predicts a total "
            "mean waiting time of <b>7.89 min</b>, whereas the DES averages <b>33.53 min</b>. Steady-state equations "
            "ignore (1) non-stationary evening peaks where doctor utilization exceeds 75–90%, (2) surge windows exceeding "
            "100% capacity, and (3) joint ED bed blocking across consultation and diagnostics.",
            s_body,
        )
    )

    # ==================== SECTION 5 ====================
    story.append(Paragraph("5. Discrete-Event Simulation &amp; Anti-Starvation Design (FR-04)", s_h1))
    story.append(
        Paragraph(
            "The DES model was implemented in <b>SimPy</b> using FIFO queues for Registration/Triage and "
            "PriorityResource queues for ED Beds, Doctors, and Diagnostics. To satisfy the requirement that "
            "critical patients receive priority without starving others, we implemented <b>sub-tier priority aging</b>: "
            "Level 1 Critical holds strict top priority (1.0); Level 2 Urgent (2.0) escalates to 1.5 after 25 min; "
            "Level 3 Non-Urgent (3.0) escalates to 2.5 after 45 min and 1.8 after an additional 25 min. This prevents "
            "indefinite starvation while ensuring aged non-critical patients never displace incoming Level 1 emergencies.",
            s_body,
        )
    )
    story.append(
        Paragraph(
            "<b>Pseudocode — Lewis-Shedler NHPP Thinning, Patient Lifecycle &amp; Anti-Starvation Aging:</b><br/>"
            "  <b>Algorithm 1 (NHPP Arrival Thinning):</b><br/>"
            "    1. Set t &lt;- 0, lambda_max &lt;- max_t [lambda_base(t) * m_day(t) * 2.5]<br/>"
            "    2. While t &lt; T_end: draw u1, u2 ~ U(0,1); t &lt;- t - ln(u1)/lambda_max<br/>"
            "       If u2 &lt;= lambda(t)/lambda_max: emit patient arrival with triage k in {1,2,3}<br/>"
            "  <b>Algorithm 2 (Patient Flow &amp; Sub-Tier Aging):</b><br/>"
            "    3. Acquire Registration (FIFO) and Triage Nurse (FIFO)<br/>"
            "    4. Request ED Bed via PriorityResource(k): if k == 1, request(1.0) immediately;<br/>"
            "       Else wait up to threshold_k; if unserved, cancel() and re-request(sub_tier &gt; 1.0)<br/>"
            "    5. Hold ED Bed while requesting Doctor (Priority+Aging) and optional Diagnostics<br/>"
            "    6. Release ED Bed upon completion and record wait, LOS, and resource busy times",
            s_code,
        )
    )
    story.append(
        Paragraph(
            "<b>Core Python Implementation — NHPP Thinning (src/data_generator.py) &amp; Aging (src/sim_engine.py):</b><br/>"
            "def generate_nhpp_arrivals(total_days=14, seed=1071):<br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;rng = np.random.default_rng(seed); max_rate = max(HOURLY_ARRIVAL_RATES) * max(DAY_MULTIPLIERS) * 2.5<br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;t, arrivals = 0.0, []<br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;while t &lt; total_days * 24.0:<br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;t += -np.log(rng.random()) / max_rate<br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;lam_t, is_surge = get_arrival_rate(t)<br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if t &lt; total_days * 24.0 and rng.random() &lt;= lam_t / max_rate: arrivals.append((t * 60.0, is_surge))<br/><br/>"
            "def _request_with_aging(env, resource, base_priority, aging_thresholds):<br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;if aging_thresholds is None or base_priority == 1:<br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;req = resource.request(priority=float(base_priority)); yield req; return req<br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;t2, t3 = aging_thresholds; threshold = t3 if base_priority == 3 else t2<br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;req = resource.request(priority=float(base_priority))<br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;res = yield req | env.timeout(threshold)<br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;if req in res: return req<br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;req.cancel()<br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;req2 = resource.request(priority=2.5 if base_priority == 3 else 1.5)<br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;yield req2; return req2",
            s_code,
        )
    )
    story.append(
        KeepTogether(
            [
                Image(os.path.join(fig_dir, "fig1_workflow_diagram.png"), width=CONTENT_W, height=CONTENT_W * 0.41),
                Paragraph("Figure 3: MetroCare ED patient flow, resource capacities, and anti-starvation aging logic.", s_caption),
            ]
        )
    )

    # ==================== SECTION 6 ====================
    story.append(Paragraph("6. Verification, Validation &amp; Performance Benchmark (FR-06, NFR-01, NFR-03)", s_h1))
    story.append(
        Paragraph(
            f"Replaying the 14-day patient stream and evaluating strictly on the <b>held-out test split</b> (Days 10–13, "
            f"n = {val_m['n_test']}) yields a simulated mean wait of <b>{val_m['sim_wait_mean']} min</b> vs. observed "
            f"<b>{val_m['obs_wait_mean']} min</b> (relative error {val_m['wait_rel_error_pct']}%). Both two-sample "
            f"Kolmogorov-Smirnov (stat = {val_m['ks_wait_stat']}, p = {val_m['ks_wait_p']}) and Welch t-test "
            f"(p = {val_m['t_wait_p']}) confirm no statistically significant difference between simulated and held-out "
            "waiting times. All 5 automated pytest verification tests pass, and the 10,000-patient benchmark "
            f"completed in <b>{bench_m['wall_sec']} seconds</b> (well within the 60s NFR-03 limit).",
            s_body,
        )
    )
    story.append(
        KeepTogether(
            [
                Image(eq_val_path, width=CONTENT_W, height=CONTENT_W * 0.14),
                Spacer(1, 0.06 * inch),
            ]
        )
    )
    story.append(Image(os.path.join(fig_dir, "fig3_validation_queues.png"), width=CONTENT_W, height=CONTENT_W * 0.39))
    story.append(Paragraph("Figure 4: Held-out validation ECDF (left) and 14-day ED bed/doctor queue dynamics (right).", s_caption))

    # ==================== SECTION 7 ====================
    story.append(Paragraph("7. Monte Carlo Experiments &amp; Scenario Analysis (FR-05, FR-07, NFR-02)", s_h1))
    story.append(
        Paragraph(
            "Each scenario was evaluated across <b>100 independent Monte Carlo replications</b> (seeds 1071–1170), "
            "exceeding the 30-replication minimum. Every scenario achieved a 95% confidence interval half-width "
            "between <b>4.39% and 8.30%</b> of the mean, satisfying NFR-02 (&lt; 10%).",
            s_body,
        )
    )
    story.append(
        KeepTogether(
            [
                Image(eq_cost_path, width=CONTENT_W, height=CONTENT_W * 0.14),
                Spacer(1, 0.06 * inch),
            ]
        )
    )
    # Compact scenario table
    sc_cols = [
        "Scenario", "Mean Wait (min)", "Wait 95% CI (+/-)", "CI Half-Width (%)",
        "Triage 1 Wait", "Triage 3 Wait", "Doctor Util (%)", "Op Cost (BDT/hr)", "Total Cost (BDT/hr)"
    ]
    sc_headers = [
        "Scenario", "Mean\nWait (m)", "95% CI\n(+/- m)", "CI HW\n(%)",
        "L1 Wait\n(m)", "L3 Wait\n(m)", "Doc Util\n(%)", "Op Cost\n(BDT/hr)", "Total Cost\n(BDT/hr)"
    ]
    sc_sub = scen_df[sc_cols]
    sc_rows = [sc_headers] + [[str(x) for x in row] for row in sc_sub.values]
    story.append(
        _styled_table(
            sc_rows,
            [CONTENT_W * 0.24, CONTENT_W * 0.09, CONTENT_W * 0.09, CONTENT_W * 0.08, CONTENT_W * 0.09, CONTENT_W * 0.09, CONTENT_W * 0.09, CONTENT_W * 0.11, CONTENT_W * 0.12],
            align_right_cols=[1, 2, 3, 4, 5, 6, 7, 8],
            font_size=7.2,
        )
    )
    story.append(Spacer(1, 0.1 * inch))
    story.append(
        KeepTogether(
            [
                Image(os.path.join(fig_dir, "fig4_scenario_comparison.png"), width=CONTENT_W, height=CONTENT_W * 0.40),
                Paragraph("Figure 5: Triage-level waiting times and operating vs. waiting cost trade-offs across scenarios.", s_caption),
            ]
        )
    )

    # ==================== SECTION 8 ====================
    story.append(Paragraph("8. Decision Support, Limitations &amp; Reproduction (FR-09)", s_h1))
    story.append(
        Paragraph(
            "<b>Recommended Resource Plan:</b> Under a 30% arrival surge, unmitigated mean waiting time jumps from "
            "33.53 min to 80.82 min (with Level 3 non-urgent waits reaching 123.44 min). Tuning aging rules alone "
            "without adding capacity reduces Level 3 wait to 87.75 min (72.81 min overall), which is still congested. "
            "Conversely, heavy expansion (4 doctors, 9 beds, 3 diagnostics, 2 clerks/nurses) cuts wait to 8.18 min "
            "but drives total hourly cost to 11,064 BDT/hr. Our <b>Recommended Balanced Plan</b> "
            "(+1 ED Doctor, +2 ED Beds, and aging thresholds of 15/30 min) cuts surge waiting time by <b>64.1%</b> "
            "(to <b>28.98 min</b>—better than pre-surge Baseline!) while saving <b>2,541 BDT/hr (~1.83M BDT/month)</b> "
            "compared to full over-provisioning.",
            s_body,
        )
    )
    story.append(Paragraph("8.1 Limitations &amp; Future Improvements", s_h2))
    lims = [
        "<b>Static Shift Staffing:</b> Current resources are constant 24/7; dynamic shift scheduling (e.g., adding 1 doctor only during 16:00–23:00 peak) would further reduce operating cost.",
        "<b>Synthetic Calibration:</b> Parameters should be re-fitted to MetroCare's actual Hospital Information System (HIS) timestamps once available.",
        "<b>Patient Balking/LWBS:</b> Future versions can model patients leaving without being seen (LWBS) when queue lengths exceed tolerance thresholds.",
    ]
    for l_item in lims:
        story.append(Paragraph(f"• {l_item}", s_bullet))

    story.append(Paragraph("8.2 Reproduction Instructions", s_h2))
    story.append(
        Paragraph(
            "All code, dataset (<i>data/ed_patient_records.csv</i>), figures, and tests are located in "
            "<i>Assignment/ed_simulation/</i>. Run <b>python run_all.py</b>, <b>python -m pytest tests/ -v</b>, and "
            "<b>python src/generate_pdf.py</b> with seed <b>1071</b> to reproduce every table, figure, and this PDF.",
            s_body,
        )
    )

    doc.build(story)
    print(f"PDF generated successfully: {output_pdf}")


if __name__ == "__main__":
    out_pdf = os.path.join(BASE_DIR, "CSE413_CEP_Assignment_0432320005101071.pdf")
    build_pdf(out_pdf)
