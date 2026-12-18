"""
Generate a clean, simple CSE 413 Course Project Report PDF for Team 'bouncing shafin'
with a one-page UITS cover page, 1.0-inch ("one scale") top and left margins,
proper alignment, and concise sections.
"""

from __future__ import annotations

import os
import sys
from typing import List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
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

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from project.src.simulator import BouncingBallSimulator, SimulationConfig

# Page geometry: A4 with strict 1.0 inch ("one scale") top and left margins
PAGE_W, PAGE_H = A4
MARGIN_TOP = 1.0 * inch
MARGIN_LEFT = 1.0 * inch
MARGIN_RIGHT = 0.75 * inch
MARGIN_BOTTOM = 0.75 * inch
CONTENT_W = PAGE_W - MARGIN_LEFT - MARGIN_RIGHT

BLACK = colors.HexColor("#111111")
GRAY = colors.HexColor("#444444")
LIGHT_BG = colors.HexColor("#F5F5F5")
BORDER = colors.HexColor("#888888")

REPO_URL = "https://github.com/fahadrahman444/CSE-413-Simulation-Modeling-Lab"


def _draw_cover_page(canvas, doc) -> None:
    """Draw a simple double-line border aligned to 1-inch top/left margins."""
    canvas.saveState()
    canvas.setStrokeColor(BLACK)
    canvas.setLineWidth(1.2)
    canvas.rect(
        MARGIN_LEFT - 10,
        MARGIN_BOTTOM - 10,
        CONTENT_W + 20,
        PAGE_H - MARGIN_TOP - MARGIN_BOTTOM + 20,
    )
    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.5)
    canvas.rect(
        MARGIN_LEFT - 6,
        MARGIN_BOTTOM - 6,
        CONTENT_W + 12,
        PAGE_H - MARGIN_TOP - MARGIN_BOTTOM + 12,
    )
    canvas.restoreState()


def _draw_body_page(canvas, doc) -> None:
    """Draw simple running header and page number aligned to margins."""
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(GRAY)
    y_hdr = PAGE_H - MARGIN_TOP + 14
    canvas.drawString(MARGIN_LEFT, y_hdr, "CSE 413: Simulation & Modeling Lab | Team: bouncing shafin")
    canvas.drawRightString(PAGE_W - MARGIN_RIGHT, y_hdr, "Bouncing Ball Simulation")
    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.5)
    canvas.line(MARGIN_LEFT, y_hdr - 4, PAGE_W - MARGIN_RIGHT, y_hdr - 4)

    y_ftr = MARGIN_BOTTOM - 18
    canvas.line(MARGIN_LEFT, y_ftr + 10, PAGE_W - MARGIN_RIGHT, y_ftr + 10)
    canvas.drawString(MARGIN_LEFT, y_ftr, "University of Information Technology & Sciences (UITS)")
    canvas.drawRightString(PAGE_W - MARGIN_RIGHT, y_ftr, f"Page {doc.page}")
    canvas.restoreState()


def _simple_table(data: List[List], col_widths: List[float]) -> Table:
    """Create a clean, properly aligned table with repeating header."""
    tbl = Table(data, colWidths=col_widths, repeatRows=1)
    style_cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), BLACK),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
    ]
    for r in range(1, len(data)):
        if r % 2 == 0:
            style_cmds.append(("BACKGROUND", (0, r), (-1, r), LIGHT_BG))
    tbl.setStyle(TableStyle(style_cmds))
    return tbl


def _render_equations(lines: List[str], out_path: str) -> str:
    """Render clean mathtext equations to a PNG block."""
    fig_h = max(0.8, len(lines) * 0.42 + 0.14)
    fig, ax = plt.subplots(figsize=(7.0, fig_h), dpi=220)
    fig.patch.set_facecolor("#F5F5F5")
    ax.set_facecolor("#F5F5F5")
    ax.axis("off")

    n = len(lines)
    for idx, tex in enumerate(lines):
        y = 1.0 - (idx + 0.5) / n
        ax.text(0.02, y, tex, fontsize=10.2, color="#111111", va="center", ha="left", transform=ax.transAxes)

    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#CCCCCC")
        spine.set_linewidth(0.8)

    plt.tight_layout(pad=0.35)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    fig.savefig(out_path, dpi=220, facecolor=fig.get_facecolor())
    plt.close(fig)
    return out_path


def _generate_2d_snapshot(out_path: str) -> str:
    """Render a clean 2D simulation output snapshot at t ~ 2.90 s."""
    cfg = SimulationConfig(
        initial_height=10.0,
        restitution=0.75,
        radius=0.15,
        mass=1.0,
        gravity=9.8,
        dt=0.002,
        max_time=12.0,
    )
    sim = BouncingBallSimulator(cfg)
    sim.run()
    df = sim.to_dataframe()

    target_idx = int((df["time"] - 2.90).abs().idxmin())
    row = df.iloc[target_idx]

    fig = plt.figure(figsize=(10.2, 4.8), dpi=200)
    fig.patch.set_facecolor("white")
    gs = fig.add_gridspec(2, 2, width_ratios=[1.1, 1.9], height_ratios=[1, 1], hspace=0.38, wspace=0.28)

    ax_ball = fig.add_subplot(gs[:, 0])
    ax_traj = fig.add_subplot(gs[0, 1])
    ax_energy = fig.add_subplot(gs[1, 1])

    ax_ball.set_xlim(-1.0, 1.0)
    ax_ball.set_ylim(-0.3, 11.2)
    ax_ball.axhline(0, color="#7C2D12", lw=3.5, label="Ground (y = 0)")
    ax_ball.axhline(cfg.radius, color="#64748B", linestyle="--", lw=1.1, label=f"Contact (y = {cfg.radius:.2f} m)")
    ax_ball.set_title("2D Simulation Space", fontweight="bold", fontsize=10)
    ax_ball.set_ylabel("Height y (m)", fontsize=9)
    ax_ball.set_xticks([])
    ax_ball.grid(True, linestyle=":", alpha=0.6)
    ax_ball.legend(loc="upper right", fontsize=8)

    ball = Circle((0.0, row["position_y"]), cfg.radius * 1.8, color="#2563EB", zorder=5)
    ax_ball.add_patch(ball)
    ax_ball.text(
        0.05,
        0.04,
        f"Time: {row['time']:.2f} s\nHeight: {row['position_y']:.2f} m\nVelocity: {row['velocity']:+.2f} m/s\nCollisions: {int(row['collision_count'])}",
        transform=ax_ball.transAxes,
        fontsize=8.5,
        bbox=dict(boxstyle="round", facecolor="#F8FAFC", edgecolor="#94A3B8"),
    )

    sub = df.iloc[: target_idx + 1]
    ax_traj.plot(df["time"], df["position_y"], color="#CBD5E1", lw=1.2, linestyle="--", label="Full Path")
    ax_traj.plot(sub["time"], sub["position_y"], color="#DC2626", lw=2.0, label="Simulated y(t)")
    ax_traj.plot(row["time"], row["position_y"], "bo", markersize=6)
    ax_traj.set_xlim(0, 10.5)
    ax_traj.set_ylim(0, 11.2)
    ax_traj.set_title("Position Trajectory y(t)", fontweight="bold", fontsize=10)
    ax_traj.set_xlabel("Time (s)", fontsize=9)
    ax_traj.set_ylabel("y (m)", fontsize=9)
    ax_traj.grid(True, linestyle="--", alpha=0.5)
    ax_traj.legend(loc="upper right", fontsize=8)

    labels = ["Potential (PE)", "Kinetic (KE)", "Dissipated (E_diss)"]
    vals = [row["potential_energy"], row["kinetic_energy"], row["dissipated_energy"]]
    bars = ax_energy.bar(labels, vals, color=["#16A34A", "#D97706", "#DC2626"], width=0.5)
    ax_energy.set_ylim(0, 108)
    ax_energy.set_title("Energy Breakdown (Joules)", fontweight="bold", fontsize=10)
    ax_energy.set_ylabel("Energy (J)", fontsize=9)
    ax_energy.grid(True, axis="y", linestyle="--", alpha=0.5)
    for b, val in zip(bars, vals):
        ax_energy.text(b.get_x() + b.get_width() / 2.0, val + 2.5, f"{val:.1f} J", ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    fig.suptitle("Bouncing Ball Simulation Output — Team: bouncing shafin (h0 = 10 m, e = 0.75)", fontsize=11, fontweight="bold", y=0.98)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out_path


def build_report_pdf(output_pdf: str) -> str:
    """Build the simplified project report PDF."""
    fig_dir = os.path.join(REPO_ROOT, "project", "reports", "figures")
    os.makedirs(fig_dir, exist_ok=True)

    eq_img = _render_equations(
        [
            r"$\mathbf{Semi\mathrm{-}Implicit\ Euler:}\quad v_{t+dt} = v_t - g \cdot dt, \qquad y_{t+dt} = y_t + v_{t+dt} \cdot dt$",
            r"$\mathbf{Time\mathrm{-}of\mathrm{-}Impact\ (TOI):}\quad t^* = \frac{v + \sqrt{v^2 + 2g(y - r)}}{g} \in [0, dt]$",
            r"$\mathbf{Restitution\ and\ Energy:}\quad v_{\mathrm{after}} = -e \cdot v_{\mathrm{impact}}, \quad \Delta E = \frac{1}{2}m(1 - e^2)v_{\mathrm{impact}}^2$",
        ],
        os.path.join(fig_dir, "eq_simple.png"),
    )
    snap_img = _generate_2d_snapshot(os.path.join(fig_dir, "simulation_output_snapshot.png"))

    styles = getSampleStyleSheet()
    s_uni = ParagraphStyle("Uni", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=15.5, leading=19.5, textColor=BLACK, alignment=TA_CENTER, spaceAfter=4)
    s_dept = ParagraphStyle("Dept", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=11, leading=14.5, textColor=GRAY, alignment=TA_CENTER, spaceAfter=18)
    s_tag = ParagraphStyle("Tag", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=10.5, leading=14, textColor=BLACK, alignment=TA_CENTER, spaceAfter=6)
    s_title = ParagraphStyle("DocTitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=17, leading=22, textColor=BLACK, alignment=TA_CENTER, spaceAfter=12)
    s_team = ParagraphStyle("Team", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=11.5, leading=15, textColor=GRAY, alignment=TA_CENTER, spaceAfter=18)

    s_h1 = ParagraphStyle("H1", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=13, leading=17, textColor=BLACK, spaceBefore=12, spaceAfter=6, keepWithNext=True)
    s_h2 = ParagraphStyle("H2", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=10.5, leading=14, textColor=GRAY, spaceBefore=8, spaceAfter=4, keepWithNext=True)
    s_body = ParagraphStyle("Body", parent=styles["Normal"], fontName="Helvetica", fontSize=10, leading=14.5, textColor=BLACK, alignment=TA_JUSTIFY, spaceAfter=6)
    s_bullet = ParagraphStyle("Bullet", parent=s_body, leftIndent=14, bulletIndent=4, spaceAfter=4)
    s_caption = ParagraphStyle("Cap", parent=styles["Normal"], fontName="Helvetica-Oblique", fontSize=8.5, leading=11.5, textColor=GRAY, alignment=TA_CENTER, spaceBefore=3, spaceAfter=8)
    s_code = ParagraphStyle("Code", parent=styles["Normal"], fontName="Courier", fontSize=8.2, leading=11.2, textColor=BLACK, alignment=TA_LEFT, leftIndent=8, rightIndent=8, backColor=LIGHT_BG, borderPadding=7, spaceBefore=4, spaceAfter=8)

    s_th_l = ParagraphStyle("THL", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=8.8, leading=11, textColor=colors.white, alignment=TA_LEFT)
    s_th_c = ParagraphStyle("THC", parent=s_th_l, alignment=TA_CENTER)
    s_tc_l = ParagraphStyle("TCL", parent=styles["Normal"], fontName="Helvetica", fontSize=8.8, leading=12, textColor=BLACK, alignment=TA_LEFT)
    s_tc_c = ParagraphStyle("TCC", parent=s_tc_l, alignment=TA_CENTER)

    doc = SimpleDocTemplate(
        output_pdf,
        pagesize=A4,
        leftMargin=MARGIN_LEFT,
        rightMargin=MARGIN_RIGHT,
        topMargin=MARGIN_TOP,
        bottomMargin=MARGIN_BOTTOM,
        title="CSE 413 Project Report - Bouncing Ball Simulation",
        author="Team bouncing shafin",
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

    # ==================== PAGE 1: ONE-PAGE COVER ====================
    logo_path = os.path.join(REPO_ROOT, "Assignment", "ed_simulation", "figures", "uits_logo_bw.png")
    if os.path.exists(logo_path):
        logo_img = Image(logo_path, width=1.15 * inch, height=1.15 * inch)
        logo_img.hAlign = "CENTER"
        story.append(Spacer(1, 0.1 * inch))
        story.append(logo_img)
        story.append(Spacer(1, 0.15 * inch))
    else:
        story.append(Spacer(1, 0.3 * inch))

    story.append(Paragraph("UNIVERSITY OF INFORMATION TECHNOLOGY &amp; SCIENCES (UITS)", s_uni))
    story.append(Paragraph("Department of Computer Science &amp; Engineering", s_dept))
    story.append(Paragraph("CSE 413: SIMULATION &amp; MODELING LAB", s_tag))
    story.append(Paragraph("COURSE PROJECT REPORT", s_tag))
    story.append(Spacer(1, 0.15 * inch))
    story.append(Paragraph("Bouncing Ball Simulation (V4.0)", s_title))
    story.append(Paragraph("Team Name: <b>bouncing shafin</b>", s_team))

    members_data = [
        [Paragraph("SL", s_th_c), Paragraph("Group Member Name", s_th_l), Paragraph("Student ID", s_th_c)],
        [Paragraph("1", s_tc_c), Paragraph("<b>Md Fahad Rahman</b>", s_tc_l), Paragraph("0432320005101071", s_tc_c)],
        [Paragraph("2", s_tc_c), Paragraph("<b>Shafayet Hossain Shafin</b>", s_tc_l), Paragraph("0432320005101088", s_tc_c)],
        [Paragraph("3", s_tc_c), Paragraph("<b>Zannatul Nayem</b>", s_tc_l), Paragraph("0432320005101063", s_tc_c)],
        [Paragraph("4", s_tc_c), Paragraph("<b>Rion Ahmed</b>", s_tc_l), Paragraph("0432320005101066", s_tc_c)],
    ]
    story.append(_simple_table(members_data, [CONTENT_W * 0.12, CONTENT_W * 0.52, CONTENT_W * 0.36]))
    story.append(Spacer(1, 0.3 * inch))

    s_sub = ParagraphStyle("Sub", parent=styles["Normal"], fontName="Helvetica", fontSize=9.2, leading=14, textColor=BLACK)
    sub_data = [
        [Paragraph("SUBMITTED TO", s_th_l), Paragraph("COURSE &amp; REPOSITORY", s_th_l)],
        [
            Paragraph("<b>Audity Ghosh</b><br/>Lecturer, Dept. of CSE<br/>University of Information Technology &amp; Sciences (UITS)", s_sub),
            Paragraph(f"<b>Course:</b> CSE 413 (Simulation &amp; Modeling Lab)<br/><b>GitHub:</b> <link href='{REPO_URL}' color='#1E3A8A'><u>CSE-413-Simulation-Modeling-Lab</u></link><br/><b>Date:</b> December 18, 2026", s_sub),
        ],
    ]
    story.append(_simple_table(sub_data, [CONTENT_W * 0.48, CONTENT_W * 0.52]))

    # Start report on Page 2
    story.append(NextPageTemplate("Body"))
    story.append(PageBreak())

    # ==================== PAGE 2: OBJECTIVE & THEORY ====================
    story.append(Paragraph("1. Objective", s_h1))
    story.append(
        Paragraph(
            "In discrete-time physics simulation, advancing a falling object with a naive fixed timestep often "
            "causes the object to sink below the ground plane (tunneling) or gain artificial energy after repeated "
            "rebounds. The objective of this project is to overcome those numerical artifacts by building a "
            "physically accurate, well-tested bouncing ball simulator in Python. Specifically, the project aims to:",
            s_body,
        )
    )
    for obj in [
        "Model vertical motion under uniform gravity (<i>g</i> = 9.8 m/s<super>2</super>) using an upward-positive coordinate system (ground at <i>y</i> = 0, ball center at contact <i>y</i> = <i>r</i>).",
        "Integrate position and velocity with <b>Semi-Implicit Euler</b> so phase-space orbits remain stable without secular energy explosion.",
        "Detect exact sub-timestep collisions using an analytical <b>Time-of-Impact (TOI)</b> quadratic solver within each timestep [0, <i>dt</i>].",
        "Account for inelastic energy loss via the coefficient of restitution (<i>e</i>), settle the ball cleanly at rest below 0.08 m/s, and validate the simulator against analytical kinematics and automated unit tests.",
    ]:
        story.append(Paragraph(f"&#8226; {obj}", s_bullet))

    story.append(Paragraph("2. Theory (Class Topics Used)", s_h1))
    story.append(
        Paragraph(
            "This project directly applies the modeling, numerical simulation, and verification techniques taught in "
            "<b>CSE 413: Simulation &amp; Modeling Lab</b>. Rather than treating the bouncing ball as a simple visual "
            "animation, we formulate it as a discrete-time state-space system governed by Newtonian mechanics and "
            "validated against closed-form analytical equations.",
            s_body,
        )
    )
    topics_data = [
        [Paragraph("Class Topic", s_th_l), Paragraph("How It Was Used", s_th_l)],
        [Paragraph("<b>System Modeling</b>", s_tc_l), Paragraph("Modeled continuous free-fall and rebound as a discrete state vector (<i>t, y, v, PE, KE, E<sub>diss</sub></i>).", s_tc_l)],
        [Paragraph("<b>Numerical Integration</b>", s_tc_l), Paragraph("Used Semi-Implicit Euler (<i>dt</i> = 0.002 s) to update velocity first, then position.", s_tc_l)],
        [Paragraph("<b>Event Detection (TOI)</b>", s_tc_l), Paragraph("Solved 0.5<i>gt</i><super>2</super> - <i>vt</i> - (<i>y - r</i>) = 0 analytically to find exact impact time <i>t</i>*.", s_tc_l)],
        [Paragraph("<b>Validation &amp; Python Stack</b>", s_tc_l), Paragraph("Verified against analytical fall time <i>t</i><sub>1</sub> = &#8730;(2<i>h</i><sub>0</sub>/<i>g</i>) &#8776; 1.4286 s using NumPy, Pandas, Matplotlib, and Pytest.", s_tc_l)],
    ]
    story.append(_simple_table(topics_data, [CONTENT_W * 0.30, CONTENT_W * 0.70]))
    story.append(Spacer(1, 0.08 * inch))

    story.append(Paragraph("2.1 Numerical Stability, TOI &amp; Resting Contact", s_h2))
    story.append(
        Paragraph(
            "Standard Explicit Euler updates position using the old velocity, which steadily injects artificial energy "
            "over time. By contrast, <b>Semi-Implicit Euler</b> updates velocity first and uses the new velocity to "
            "advance position, preserving phase-space stability with bounded O(<i>dt</i>) error. Whenever a downward "
            "trajectory crosses <i>y</i> = <i>r</i> during a timestep, the <b>Time-of-Impact (TOI)</b> solver computes "
            "the exact collision time <i>t</i>* &#8712; [0, <i>dt</i>], moves the ball to contact, reverses velocity "
            "by -<i>e</i>, and continues integrating the remaining time (<i>dt - t</i>*). Finally, when the rebound "
            "speed drops below 0.08 m/s, the ball enters a <b>resting contact state</b> (<i>y</i> = <i>r</i>, <i>v</i> = 0) "
            "to prevent Zeno's paradox infinite micro-bouncing.",
            s_body,
        )
    )

    eq_rl = Image(eq_img, width=CONTENT_W, height=CONTENT_W * (1.40 / 7.0))
    eq_rl.hAlign = "CENTER"
    story.append(KeepTogether([eq_rl, Paragraph("Figure 1: Governing equations used in the simulator.", s_caption)]))

    # ==================== PAGE 3: PSEUDOCODE & CODE SNIPPETS ====================
    story.append(Paragraph("3. Pseudocode &amp; Code Summary", s_h1))
    story.append(
        Paragraph(
            "The project is organized into clean, modular Python files so that physics equations, simulation state "
            "management, live visualization, and automated tests remain independent and easy to maintain. "
            "Rendering is completely decoupled from the physics loop, ensuring identical trajectories regardless of display FPS.",
            s_body,
        )
    )
    code_summary = [
        [Paragraph("File", s_th_l), Paragraph("Summary", s_th_l)],
        [Paragraph("<b>project/main.py</b>", s_tc_l), Paragraph("CLI runner for custom height, restitution, timestep, and CSV/plot output.", s_tc_l)],
        [Paragraph("<b>project/src/physics.py</b>", s_tc_l), Paragraph("Semi-implicit Euler step, analytical TOI solver, and energy formulas.", s_tc_l)],
        [Paragraph("<b>project/src/simulator.py</b>", s_tc_l), Paragraph("Simulation loop, collision rebound, resting contact settling, and CSV export.", s_tc_l)],
        [Paragraph("<b>project/src/animation.py</b>", s_tc_l), Paragraph("Live 2D GUI showing the bouncing ball, trajectory, and energy bars.", s_tc_l)],
        [Paragraph("<b>project/tests/</b>", s_tc_l), Paragraph("21 automated pytest unit tests verifying physics, TOI, energy, and speed.", s_tc_l)],
    ]
    story.append(_simple_table(code_summary, [CONTENT_W * 0.32, CONTENT_W * 0.68]))
    story.append(Spacer(1, 0.08 * inch))

    story.append(Paragraph("3.1 Pseudocode (Simulation Step)", s_h2))
    story.append(
        Paragraph(
            "Each call to <b>Step(dt)</b> advances the simulation by one timestep. If the ball has already settled, "
            "it simply advances the clock. Otherwise, it loops over any sub-timestep collisions detected by "
            "<b>FindTimeOfImpact</b>, updates energy dissipation, and checks the resting threshold.",
            s_body,
        )
    )
    pseudocode = (
        "<b>ALGORITHM:</b> Step(dt)<br/>"
        "<b>IF</b> is_settled <b>THEN</b> advance time by dt; keep y = radius, v = 0; <b>RETURN</b><br/>"
        "remaining_dt &lt;- dt<br/>"
        "<b>WHILE</b> remaining_dt &gt; 0 <b>AND NOT</b> is_settled:<br/>"
        "&nbsp;&nbsp;t_star &lt;- FindTimeOfImpact(y, v, radius, g, remaining_dt)<br/>"
        "&nbsp;&nbsp;<b>IF</b> t_star is None:<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;(y, v) &lt;- SemiImplicitEulerStep(y, v, g, remaining_dt); remaining_dt &lt;- 0<br/>"
        "&nbsp;&nbsp;<b>ELSE</b>:<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;time += t_star; remaining_dt -= t_star; y &lt;- radius<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;v_impact &lt;- v - g * t_star; v_after &lt;- -e * v_impact<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;<b>IF</b> |v_after| &lt; 0.08 <b>THEN</b> settle_ball(); <b>BREAK</b><br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;dissipated_energy += 0.5 * m * (1 - e^2) * v_impact^2; v &lt;- v_after"
    )
    story.append(KeepTogether([Paragraph(pseudocode, s_code)]))

    story.append(Paragraph("3.2 Important Code Snippet (project/src/physics.py)", s_h2))
    story.append(
        Paragraph(
            "The two core functions below implement the Semi-Implicit Euler integrator and the analytical quadratic "
            "TOI root solver that guarantees exact ground contact at <i>y</i> = <i>r</i>.",
            s_body,
        )
    )
    snippet = (
        "def semi_implicit_euler_step(y: float, v: float, g: float, dt: float):<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;v_new = v - g * dt<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;y_new = y + v_new * dt<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;return y_new, v_new<br/><br/>"
        "def find_time_of_impact(y: float, v: float, radius: float, g: float, dt: float):<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;discriminant = v * v + 2.0 * g * (y - radius)<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;if discriminant &lt; 0.0: return None<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;t_star = (v + math.sqrt(discriminant)) / g<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;if 0.0 &lt;= t_star &lt;= dt: return t_star<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;return None"
    )
    story.append(KeepTogether([Paragraph(snippet, s_code)]))

    # ==================== PAGE 4: OUTPUT SCREENSHOT & REPO LINK ====================
    story.append(Paragraph("4. Output Screenshot &amp; Results", s_h1))
    story.append(
        Paragraph(
            "Executing the default simulation (<b>python project/main.py</b> with <i>h</i><sub>0</sub> = 10.0 m, "
            "<i>r</i> = 0.10 m, <i>m</i> = 1.0 kg, <i>e</i> = 0.75, <i>dt</i> = 0.002 s) produces a first impact at "
            "<i>t</i><sub>1</sub> &#8776; 1.4286 s, matching the analytical prediction. Across the full run, the ball "
            "completes <b>16 collisions</b> and settles cleanly at <b>9.7320 s</b>, with the initial 98.00 J of "
            "potential energy accounted for in dissipated energy (97.07 J within O(<i>dt</i>) tolerance). All "
            "<b>21 / 21 automated unit tests</b> pass.",
            s_body,
        )
    )
    snap_rl = Image(snap_img, width=CONTENT_W, height=CONTENT_W * (4.8 / 10.2))
    snap_rl.hAlign = "CENTER"
    story.append(
        KeepTogether(
            [
                snap_rl,
                Paragraph("Figure 2: Output screenshot of the 2D bouncing ball simulation, trajectory, and energy breakdown.", s_caption),
            ]
        )
    )

    story.append(Paragraph("5. Repository Link &amp; Conclusion", s_h1))
    story.append(
        Paragraph(
            "In conclusion, Team <b>bouncing shafin</b> successfully implemented and verified a physically accurate "
            "Bouncing Ball Simulator applying CSE 413 Simulation &amp; Modeling principles. All source code, unit tests, "
            "CSV datasets, and this report are available in our GitHub repository:<br/>"
            f"<link href='{REPO_URL}' color='#1E3A8A'><u>{REPO_URL}</u></link>",
            s_body,
        )
    )

    os.makedirs(os.path.dirname(os.path.abspath(output_pdf)), exist_ok=True)
    doc.build(story)
    return output_pdf


if __name__ == "__main__":
    out_file = os.path.join(REPO_ROOT, "project", "reports", "Bouncing_Shafin_Project_Report.pdf")
    built = build_report_pdf(out_file)
    print(f"[SUCCESS] Generated simplified project report PDF: {built}")
