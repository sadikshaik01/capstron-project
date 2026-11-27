"""Generate all 7 verified capstone report figures (PNG + editable SVG).

Outputs are saved strictly under ``report_figures/`` without modifying any
existing project source code, configurations, or experiment artifacts.
"""
from __future__ import annotations

from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
import numpy as np

OUT_DIR = Path(__file__).resolve().parent

# Typography & vector SVG settings
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 9.5,
        "axes.edgecolor": "#1B3B6F",
        "axes.linewidth": 0.9,
        "svg.fonttype": "none",  # Keep text editable in SVG
        "figure.facecolor": "#FFFFFF",
        "axes.facecolor": "#FFFFFF",
    }
)

# Navy-blue & light-blue engineering palette
NAVY_DARK = "#0F2C59"
NAVY = "#1B3B6F"
BLUE_MID = "#2B6CB0"
BLUE_LIGHT = "#EBF4FF"
BLUE_PALE = "#F4F8FD"
BORDER_BLUE = "#4A7BB7"
SLATE = "#334155"
GRAY_LIGHT = "#F8FAFC"
GRAY_BORDER = "#94A3B8"
GREEN_BG = "#ECFDF5"
GREEN_FG = "#065F46"
RED_BG = "#FEF2F2"
RED_FG = "#991B1B"
AMBER_BG = "#FFFBEB"
AMBER_FG = "#92400E"


def _save_fig(fig: plt.Figure, stem: str) -> None:
    png_path = OUT_DIR / f"{stem}.png"
    svg_path = OUT_DIR / f"{stem}.svg"
    fig.savefig(png_path, dpi=300, bbox_inches="tight", facecolor="#FFFFFF")
    fig.savefig(svg_path, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


def _draw_box(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    body: str = "",
    *,
    fc: str = BLUE_LIGHT,
    ec: str = NAVY,
    title_color: str = NAVY_DARK,
    body_color: str = SLATE,
    lw: float = 1.3,
    title_size: float = 9.2,
    body_size: float = 8.0,
    header_band: bool = False,
    band_h: float | None = None,
) -> None:
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.008,rounding_size=0.012",
        facecolor=fc,
        edgecolor=ec,
        linewidth=lw,
        zorder=2,
    )
    ax.add_patch(patch)

    if header_band and body:
        bh = band_h if band_h is not None else min(0.052, h * 0.28)
        band = FancyBboxPatch(
            (x, y + h - bh),
            w,
            bh,
            boxstyle="round,pad=0.008,rounding_size=0.010",
            facecolor=ec,
            edgecolor=ec,
            linewidth=lw,
            zorder=3,
        )
        ax.add_patch(band)
        ax.text(
            x + w / 2,
            y + h - bh / 2,
            title,
            ha="center",
            va="center",
            fontsize=title_size,
            fontweight="bold",
            color="#FFFFFF",
            zorder=4,
        )
        ax.text(
            x + w / 2,
            y + (h - bh) / 2,
            body,
            ha="center",
            va="center",
            fontsize=body_size,
            color=body_color,
            linespacing=1.32,
            zorder=4,
        )
    elif body:
        ax.text(
            x + w / 2,
            y + h * 0.68,
            title,
            ha="center",
            va="center",
            fontsize=title_size,
            fontweight="bold",
            color=title_color,
            zorder=4,
        )
        ax.text(
            x + w / 2,
            y + h * 0.31,
            body,
            ha="center",
            va="center",
            fontsize=body_size,
            color=body_color,
            linespacing=1.28,
            zorder=4,
        )
    else:
        ax.text(
            x + w / 2,
            y + h / 2,
            title,
            ha="center",
            va="center",
            fontsize=title_size,
            fontweight="bold",
            color=title_color,
            linespacing=1.28,
            zorder=4,
        )


def _draw_arrow(
    ax: plt.Axes,
    start: tuple[float, float],
    end: tuple[float, float],
    *,
    color: str = NAVY,
    lw: float = 1.4,
    label: str = "",
    label_offset: tuple[float, float] = (0.0, 0.015),
    rad: float = 0.0,
    ls: str = "-",
) -> None:
    arr = FancyArrowPatch(
        start,
        end,
        arrowstyle="-|>,head_length=6,head_width=3.5",
        connectionstyle=f"arc3,rad={rad}",
        color=color,
        linewidth=lw,
        linestyle=ls,
        zorder=5,
    )
    ax.add_patch(arr)
    if label:
        mx = (start[0] + end[0]) / 2 + label_offset[0]
        my = (start[1] + end[1]) / 2 + label_offset[1]
        ax.text(
            mx,
            my,
            label,
            ha="center",
            va="center",
            fontsize=7.6,
            color=color,
            fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.15", facecolor="#FFFFFF", edgecolor="none", alpha=0.92),
            zorder=6,
        )


def _setup_canvas(title: str, subtitle: str, figsize: tuple[float, float] = (12.8, 7.0)) -> tuple[plt.Figure, plt.Axes]:
    fig, ax = plt.subplots(figsize=figsize)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    ax.text(0.5, 0.97, title, ha="center", va="top", fontsize=13.5, fontweight="bold", color=NAVY_DARK)
    ax.text(0.5, 0.93, subtitle, ha="center", va="top", fontsize=9.2, color=SLATE)
    return fig, ax


# ---------------------------------------------------------------------------
# Figure 0.1 - Project Mechanism and Evidence Boundary
# ---------------------------------------------------------------------------
def generate_figure_0_1() -> None:
    fig, ax = _setup_canvas(
        "Figure 0.1: Project Mechanism and Evidence Boundary",
        "KLCAP-2026-00160 — Separation of Verified Measurements, Software Proxy Estimates, and Unsupported Hardware Claims",
        figsize=(13.4, 7.3),
    )

    # Left Column: Core Mechanism
    _draw_box(
        ax, 0.025, 0.70, 0.28, 0.165,
        "1. Leakage-Resistant Data Pipeline",
        "UCI Bank Marketing (45,211 x 17)\nExclude post-call 'duration' -> 50 features\nStratified 64/16/20 split (seed=42)",
        fc=BLUE_LIGHT, ec=NAVY, header_band=True, band_h=0.044, title_size=8.8, body_size=7.8,
    )
    _draw_box(
        ax, 0.025, 0.475, 0.28, 0.165,
        "2. Multi-Fidelity Search (O3)",
        "Custom Successive Halving (eta=2.0)\nRungs: 12.5% -> 25% -> 50% -> 100%\n12 -> 6 -> 3 -> 1 candidates (22 evals)",
        fc=BLUE_LIGHT, ec=NAVY, header_band=True, band_h=0.044, title_size=8.8, body_size=7.8,
    )
    _draw_box(
        ax, 0.025, 0.25, 0.28, 0.165,
        "3. Constrained Pareto & Explainability",
        "Feasibility filter (min_roc_auc >= 0.70)\nKnee-point selection (cand_001_rf)\nVal permutation importance & threshold",
        fc=BLUE_LIGHT, ec=NAVY, header_band=True, band_h=0.044, title_size=8.8, body_size=7.8,
    )
    _draw_box(
        ax, 0.025, 0.05, 0.28, 0.13,
        "4. Single Held-Out Test Evaluation",
        "9,043 test rows evaluated strictly once\nROC-AUC: 0.79746 | ECE: 0.01474",
        fc=BLUE_PALE, ec=BLUE_MID, title_size=8.8, body_size=7.8,
    )
    _draw_arrow(ax, (0.165, 0.692), (0.165, 0.648))
    _draw_arrow(ax, (0.165, 0.467), (0.165, 0.423))
    _draw_arrow(ax, (0.165, 0.242), (0.165, 0.188))

    # Evidence Boundary Divider
    ax.plot([0.345, 0.345], [0.04, 0.875], color=NAVY, linestyle="--", linewidth=1.6, zorder=2)
    ax.text(
        0.345, 0.892, "EVIDENCE BOUNDARY",
        ha="center", va="center", fontsize=8.0, fontweight="bold", color="#FFFFFF",
        bbox=dict(boxstyle="round,pad=0.22", facecolor=NAVY, edgecolor="none"),
    )

    # Middle Column: Directly Verified / Measured Evidence
    _draw_box(
        ax, 0.38, 0.47, 0.285, 0.395,
        "DIRECTLY MEASURED & VERIFIED",
        "Wall-Clock Search Runtime:\n"
        "  • O2 FLAML (120s): 120.050 s\n"
        "  • O3 Multi-Fidelity: 28.7765 s (4.17x faster)\n\n"
        "Process Telemetry (psutil):\n"
        "  • CPU % & Peak RSS Memory (MB)\n\n"
        "Predictive & Calibration Metrics:\n"
        "  • O3 Test ROC-AUC: 0.79746 (vs O2 0.79878)\n"
        "  • Test ECE: 0.01474 (<= 0.05 bound)\n"
        "  • Automated Tests: 129/129 PASS",
        fc=GREEN_BG, ec=GREEN_FG, body_color="#1E293B", header_band=True, band_h=0.046,
        title_size=8.6, body_size=7.6,
    )

    # Right Column: Proxy Estimates
    _draw_box(
        ax, 0.695, 0.47, 0.28, 0.395,
        "PROXY ESTIMATES (NOT MEASURED)",
        "TDP CPU Linear Proxy Model:\n"
        "  • is_measured = False (proxy_estimated)\n"
        "  • Idle 15.0 W to Max TDP 65.0 W (12 CPUs)\n"
        "  • O3 Proxy Energy: 189.22 J (cand_001_rf)\n\n"
        "Carbon Proxy Status (run 0a6a38e4):\n"
        "  • carbon_status = 'unavailable'\n"
        "  • grid_carbon_intensity = null\n"
        "  • No physical power meter used",
        fc=AMBER_BG, ec=AMBER_FG, body_color="#1E293B", header_band=True, band_h=0.046,
        title_size=8.6, body_size=7.6,
    )

    # Bottom Right: Unsupported Claims
    _draw_box(
        ax, 0.38, 0.05, 0.595, 0.365,
        "OUT-OF-SCOPE / UNSUPPORTED CLAIMS (EXPLICITLY EXCLUDED)",
        "1. Direct Hardware Energy Measurement:\n"
        "   • Windows AMD64 lacks Intel RAPL / IPMI counters (status = 'hardware_unsupported').\n"
        "   • O2 baseline energy is null; no measured energy reduction is claimed.\n\n"
        "2. Measured Carbon Emission Reduction:\n"
        "   • No live grid telemetry or physical power meter was connected.\n\n"
        "3. Quality Superiority (KPI-1) & Multi-Trial Latency Bounds (KPI-2):\n"
        "   • KPI-1 (+5% AUC target) is FAIL (-0.165% vs matched O2 0.79878; -1.061% vs 0.80601).\n"
        "   • KPI-2 p95/p99 requires >= 30 repeated trials; current evidence is single-run timing.",
        fc=RED_BG, ec=RED_FG, body_color="#1E293B", header_band=True, band_h=0.046,
        title_size=8.6, body_size=7.6,
    )

    # Clean non-crossing arrows from Mechanism to Evidence columns
    _draw_arrow(ax, (0.312, 0.56), (0.373, 0.65), color=GREEN_FG, ls="-")
    _draw_arrow(ax, (0.52, 0.462), (0.52, 0.422), color=NAVY, ls="-")
    _draw_arrow(ax, (0.835, 0.462), (0.835, 0.422), color=AMBER_FG, ls="--")

    _save_fig(fig, "figure_0_1")


# ---------------------------------------------------------------------------
# Figure 4.1 - Proposed System Architecture
# ---------------------------------------------------------------------------
def generate_figure_4_1() -> None:
    fig, ax = _setup_canvas(
        "Figure 4.1: Proposed System Architecture",
        "KLCAP-2026-00160 — Layered Modular Architecture Implemented in src/, scripts/, and results/",
        figsize=(13.2, 7.6),
    )

    # Layer 1: Presentation & API
    _draw_box(ax, 0.04, 0.735, 0.92, 0.155, "", "", fc=BLUE_PALE, ec=NAVY, lw=1.4)
    ax.text(0.5, 0.870, "Presentation, REST API & Persistence Layer", ha="center", va="center",
            fontsize=9.6, fontweight="bold", color=NAVY_DARK)
    _draw_box(ax, 0.06, 0.750, 0.27, 0.095, "12-Section Web Dashboard", "src/web/index.html (HTML5/Canvas SPA)", fc="#FFFFFF", ec=BLUE_MID, title_size=8.5, body_size=7.5)
    _draw_box(ax, 0.365, 0.750, 0.27, 0.095, "Stdlib REST API Server", "src/api/server.py (ThreadingHTTPServer)", fc="#FFFFFF", ec=BLUE_MID, title_size=8.5, body_size=7.5)
    _draw_box(ax, 0.67, 0.750, 0.27, 0.095, "SQLite Persistence & CLI", "src/db/database.py (experiments.db)", fc="#FFFFFF", ec=BLUE_MID, title_size=8.5, body_size=7.5)

    # Layer 2: Experiment Orchestration & Verification
    _draw_box(ax, 0.04, 0.515, 0.92, 0.165, "", "", fc=BLUE_PALE, ec=NAVY, lw=1.4)
    ax.text(0.5, 0.660, "Experiment Orchestration, Explainability & Verification Layer", ha="center", va="center",
            fontsize=9.6, fontweight="bold", color=NAVY_DARK)
    _draw_box(ax, 0.06, 0.530, 0.20, 0.105, "O2 FLAML Baseline", "src/experiments/baseline.py\nReference AutoML", fc="#FFFFFF", ec=BORDER_BLUE, title_size=8.4, body_size=7.3)
    _draw_box(ax, 0.285, 0.530, 0.21, 0.105, "O3 Multi-Fidelity Runner", "multifidelity_experiment.py\nBudget & artifact pipeline", fc=BLUE_LIGHT, ec=NAVY, title_size=8.4, body_size=7.3)
    _draw_box(ax, 0.52, 0.530, 0.21, 0.105, "Explainability & Threshold", "explainability.py\nPerm. imp., F1 thresh, ablation", fc="#FFFFFF", ec=BORDER_BLUE, title_size=8.4, body_size=7.3)
    _draw_box(ax, 0.755, 0.530, 0.185, 0.105, "Acceptance Harness", "acceptance.py\nAC-1..4 & NT-1..6", fc="#FFFFFF", ec=BORDER_BLUE, title_size=8.4, body_size=7.3)

    # Layer 3: Core Optimization & Metrics
    _draw_box(ax, 0.04, 0.285, 0.92, 0.175, "", "", fc=BLUE_LIGHT, ec=NAVY, lw=1.4)
    ax.text(0.5, 0.440, "Core Multi-Fidelity Optimization, Selection & Telemetry Layer", ha="center", va="center",
            fontsize=9.6, fontweight="bold", color=NAVY_DARK)
    _draw_box(ax, 0.06, 0.300, 0.20, 0.115, "Search Space & Estimators", "src/optimization/space.py\nrf, extra_tree, lrl1, lrl2", fc="#FFFFFF", ec=NAVY, title_size=8.4, body_size=7.3)
    _draw_box(ax, 0.285, 0.300, 0.21, 0.115, "Successive Halving Engine", "successive_halving.py\nRungs, early stopping, budget", fc="#FFFFFF", ec=NAVY, title_size=8.4, body_size=7.3)
    _draw_box(ax, 0.52, 0.300, 0.21, 0.115, "Constrained Pareto Selector", "pareto.py\nFeasibility + knee-point + TDP", fc="#FFFFFF", ec=NAVY, title_size=8.4, body_size=7.3)
    _draw_box(ax, 0.755, 0.300, 0.185, 0.115, "Metrics & Telemetry", "src/metrics/* & telemetry.py\nROC-AUC, ECE, regret, slices", fc="#FFFFFF", ec=NAVY, title_size=8.4, body_size=7.3)

    # Layer 4: Data Ingestion & Leakage-Resistant Preprocessing
    _draw_box(ax, 0.04, 0.06, 0.92, 0.170, "", "", fc=GRAY_LIGHT, ec=NAVY, lw=1.4)
    ax.text(0.5, 0.210, "Data Ingestion, Validation, Splitting & Leakage-Resistant Preprocessing Layer", ha="center", va="center",
            fontsize=9.6, fontweight="bold", color=NAVY_DARK)
    _draw_box(ax, 0.06, 0.075, 0.21, 0.110, "Dataset & Registry", "bank/bank-full.csv (45,211x17)\nloader.py & registry.py", fc="#FFFFFF", ec=GRAY_BORDER, title_size=8.4, body_size=7.3)
    _draw_box(ax, 0.295, 0.075, 0.20, 0.110, "Schema Validator", "src/data/validator.py\nTypes, domains, missingness", fc="#FFFFFF", ec=GRAY_BORDER, title_size=8.4, body_size=7.3)
    _draw_box(ax, 0.52, 0.075, 0.20, 0.110, "Stratified Splitter", "src/data/splitter.py\n64/16/20 zero-overlap split", fc="#FFFFFF", ec=GRAY_BORDER, title_size=8.4, body_size=7.3)
    _draw_box(ax, 0.745, 0.075, 0.195, 0.110, "Train-Only Preprocessor", "preprocessing.py (50 features)\nExcludes 'duration'", fc="#FFFFFF", ec=GRAY_BORDER, title_size=8.4, body_size=7.3)

    # Vertical inter-layer arrows
    _draw_arrow(ax, (0.50, 0.730), (0.50, 0.685))
    _draw_arrow(ax, (0.39, 0.510), (0.39, 0.465))
    _draw_arrow(ax, (0.62, 0.510), (0.62, 0.465))
    _draw_arrow(ax, (0.39, 0.280), (0.39, 0.235))
    _draw_arrow(ax, (0.84, 0.280), (0.84, 0.235))

    _save_fig(fig, "figure_4_1")


# ---------------------------------------------------------------------------
# Figure 4.2 - Successive Halving Schedule (12 -> 6 -> 3 -> 1)
# ---------------------------------------------------------------------------
def generate_figure_4_2() -> None:
    fig = plt.figure(figsize=(12.8, 6.5))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.15, 1.0], wspace=0.24)

    # Left subplot: Candidate progression & pruning bar chart
    ax1 = fig.add_subplot(gs[0, 0])
    rungs = ["Rung 1\n(12.5% Data\n3,616 rows)", "Rung 2\n(25.0% Data\n7,233 rows)", "Rung 3\n(50.0% Data\n14,467 rows)", "Rung 4\n(100.0% Data\n28,934 rows)"]
    evaluated = np.array([12, 6, 3, 1])
    promoted_or_completed = np.array([6, 3, 1, 1])
    pruned = np.array([6, 3, 2, 0])

    x = np.arange(len(rungs))
    width = 0.64

    ax1.bar(x, promoted_or_completed, width, label="Promoted / Completed", color=NAVY, edgecolor=NAVY_DARK)
    ax1.bar(x, pruned, width, bottom=promoted_or_completed, label="Stopped Early (Pruned)", color="#90CDF4", edgecolor=BLUE_MID, hatch="//")

    for idx in range(len(x)):
        ax1.text(x[idx], evaluated[idx] + 0.35, f"Evaluated: {evaluated[idx]}", ha="center", va="bottom",
                 fontsize=8.6, fontweight="bold", color=NAVY_DARK)
        if promoted_or_completed[idx] > 0:
            lbl = "1 Done" if idx == 3 else f"{promoted_or_completed[idx]} Promoted"
            ax1.text(x[idx], promoted_or_completed[idx] / 2, lbl, ha="center", va="center",
                     fontsize=7.5, fontweight="bold", color="#FFFFFF")
        if pruned[idx] > 0:
            ax1.text(x[idx], promoted_or_completed[idx] + pruned[idx] / 2, f"{pruned[idx]} Pruned",
                     ha="center", va="center", fontsize=7.5, fontweight="bold", color=NAVY_DARK)

    ax1.set_xticks(x)
    ax1.set_xticklabels(rungs, fontsize=8.5)
    ax1.set_ylabel("Number of Candidates", fontsize=9.5, fontweight="bold", color=NAVY_DARK)
    ax1.set_ylim(0, 14.5)
    ax1.set_title("A. Candidate Progression & Pruning (Total = 22 Evaluations)", fontsize=10.3, fontweight="bold", color=NAVY_DARK, pad=10)
    ax1.grid(axis="y", linestyle=":", alpha=0.5, color=GRAY_BORDER)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.legend(loc="upper right", frameon=True, facecolor="#FFFFFF", edgecolor=GRAY_BORDER, fontsize=8.3)

    # Right subplot: Schedule schematic & verified run 0a6a38e4 outcomes
    ax2 = fig.add_subplot(gs[0, 1])
    ax2.set_xlim(0, 1)
    ax2.set_ylim(0, 1)
    ax2.axis("off")
    ax2.set_title("B. Successive Halving Schedule (eta = 2.0, seed = 42)", fontsize=10.3, fontweight="bold", color=NAVY_DARK, pad=10)

    stages = [
        (0.76, "Rung 1 — Fidelity 12.5% (3,616 train rows)", "12 candidates sampled (rf, extra_tree, lrl1, lrl2)\n6 PROMOTED | 6 STOPPED_EARLY", BLUE_LIGHT, NAVY),
        (0.54, "Rung 2 — Fidelity 25.0% (7,233 train rows)", "6 promoted candidates evaluated\n3 PROMOTED | 3 STOPPED_EARLY", BLUE_LIGHT, NAVY),
        (0.32, "Rung 3 — Fidelity 50.0% (14,467 train rows)", "3 promoted candidates evaluated\n1 PROMOTED | 2 STOPPED_EARLY", BLUE_LIGHT, NAVY),
        (0.10, "Rung 4 — Fidelity 100.0% (28,934 train rows)", "1 finalist (cand_001_rf) COMPLETED\nVal ROC-AUC: 0.79833 | Total time: 28.7765 s", GREEN_BG, GREEN_FG),
    ]
    for y, t, b, fc, ec in stages:
        _draw_box(ax2, 0.04, y, 0.92, 0.16, t, b, fc=fc, ec=ec, title_size=8.6, body_size=7.8)

    _draw_arrow(ax2, (0.50, 0.752), (0.50, 0.708), label="Top 1/2 (6)")
    _draw_arrow(ax2, (0.50, 0.532), (0.50, 0.488), label="Top 1/2 (3)")
    _draw_arrow(ax2, (0.50, 0.312), (0.50, 0.268), label="Top 1")

    fig.suptitle(
        "Figure 4.2: Successive Halving Schedule (o3_multifidelity_20261110T140247Z_0a6a38e4)",
        fontsize=13.0, fontweight="bold", color=NAVY_DARK, y=0.99,
    )
    _save_fig(fig, "figure_4_2")


# ---------------------------------------------------------------------------
# Figure 4.3 - End-to-End System Workflow
# ---------------------------------------------------------------------------
def generate_figure_4_3() -> None:
    fig, ax = _setup_canvas(
        "Figure 4.3: End-to-End System Workflow",
        "Execution Flow from Raw Dataset Ingestion to Single Held-Out Test Evaluation and Artifact Persistence",
        figsize=(13.0, 6.7),
    )

    _draw_box(ax, 0.03, 0.60, 0.19, 0.22, "1. Load & Validate", "bank/bank-full.csv\n45,211 rows, 17 cols\nSchema & domain check", fc=BLUE_LIGHT, ec=NAVY, header_band=True, band_h=0.05)
    _draw_box(ax, 0.27, 0.60, 0.19, 0.22, "2. Stratified Split", "64/16/20 (seed=42)\nTrain: 28,934 | Val: 7,234\nTest: 9,043 (isolated)", fc=BLUE_LIGHT, ec=NAVY, header_band=True, band_h=0.05)
    _draw_box(ax, 0.51, 0.60, 0.20, 0.22, "3. Train-Only Prep", "Exclude 'duration'\nFit ColumnTransformer\non Train -> 50 features", fc=BLUE_LIGHT, ec=NAVY, header_band=True, band_h=0.05)
    _draw_box(ax, 0.76, 0.60, 0.21, 0.22, "4. Multi-Fidelity Search", "Successive Halving\n12->6->3->1 (22 evals)\n120s budget (28.7765s)", fc=BLUE_LIGHT, ec=NAVY, header_band=True, band_h=0.05)

    _draw_arrow(ax, (0.228, 0.71), (0.262, 0.71))
    _draw_arrow(ax, (0.468, 0.71), (0.502, 0.71))
    _draw_arrow(ax, (0.718, 0.71), (0.752, 0.71))

    _draw_arrow(ax, (0.865, 0.592), (0.865, 0.428))

    _draw_box(ax, 0.76, 0.18, 0.21, 0.24, "5. Pareto Selection", "Feasibility: ROC-AUC>=0.70\nStrategy: knee_point\nRefit cand_001_rf on Train", fc=BLUE_PALE, ec=NAVY, header_band=True, band_h=0.05)
    _draw_box(ax, 0.51, 0.18, 0.20, 0.24, "6. Val Explainability", "Permutation Imp. (Val)\nF1 Threshold (0.2045)\nZero-ablation sensitivity", fc=BLUE_PALE, ec=NAVY, header_band=True, band_h=0.05)
    _draw_box(ax, 0.27, 0.18, 0.19, 0.24, "7. Held-Out Test Eval", "Evaluated strictly once\nTest AUC: 0.79746\nECE: 0.01474 | Slices", fc=GREEN_BG, ec=GREEN_FG, header_band=True, band_h=0.05)
    _draw_box(ax, 0.03, 0.18, 0.19, 0.24, "8. Persist & Serve", "Model .joblib, JSON, CSV\nSQLite experiments.db\nREST API & Dashboard", fc=GRAY_LIGHT, ec=NAVY, header_band=True, band_h=0.05)

    _draw_arrow(ax, (0.752, 0.30), (0.718, 0.30))
    _draw_arrow(ax, (0.502, 0.30), (0.468, 0.30))
    _draw_arrow(ax, (0.262, 0.30), (0.228, 0.30))

    ax.text(
        0.50, 0.07,
        "Leakage Guard: Validation data drives search, Pareto selection, permutation importance, and threshold tuning. Test set (9,043 rows) is touched strictly once in Step 7.",
        ha="center", va="center", fontsize=8.5, fontweight="bold", color=NAVY_DARK,
        bbox=dict(boxstyle="round,pad=0.35", facecolor=BLUE_LIGHT, edgecolor=BORDER_BLUE),
    )

    _save_fig(fig, "figure_4_3")


# ---------------------------------------------------------------------------
# Figure 4.4 - Dataset Partition and Preprocessing Flow
# ---------------------------------------------------------------------------
def generate_figure_4_4() -> None:
    fig, ax = _setup_canvas(
        "Figure 4.4: Dataset Partition and Preprocessing Flow",
        "Leakage-Resistant 64/16/20 Stratified Splitting and Train-Only ColumnTransformer Encoding",
        figsize=(12.8, 6.9),
    )

    _draw_box(
        ax, 0.04, 0.66, 0.24, 0.20,
        "Raw UCI Bank Marketing",
        "File: bank/bank-full.csv\n45,211 records | 17 columns\nTarget: y in {'no', 'yes'}",
        fc=BLUE_LIGHT, ec=NAVY, header_band=True, band_h=0.048,
    )

    _draw_box(
        ax, 0.04, 0.36, 0.24, 0.19,
        "Feature & Target Policy",
        "Exclude 'duration' (post-call leak)\nRemove target 'y' from X matrices\n15 remaining input features",
        fc=RED_BG, ec=RED_FG, header_band=True, band_h=0.048,
    )
    _draw_arrow(ax, (0.16, 0.652), (0.16, 0.558))

    _draw_box(
        ax, 0.35, 0.62, 0.24, 0.24,
        "Stratified Two-Stage Split",
        "src/data/splitter.py (seed=42)\n1) Hold out 20% Test (9,043)\n2) Split 80% Dev into 64/16\nassert_no_overlap() = PASS",
        fc=BLUE_PALE, ec=NAVY, header_band=True, band_h=0.048,
    )
    _draw_arrow(ax, (0.288, 0.76), (0.342, 0.76))

    _draw_box(ax, 0.35, 0.40, 0.24, 0.12, "Training Partition (64%)", "28,934 records | FIT + TRANSFORM", fc=BLUE_LIGHT, ec=NAVY, title_size=8.8, body_size=8.0)
    _draw_box(ax, 0.35, 0.24, 0.24, 0.12, "Validation Partition (16%)", "7,234 records | TRANSFORM ONLY", fc="#FFFFFF", ec=BLUE_MID, title_size=8.8, body_size=8.0)
    _draw_box(ax, 0.35, 0.08, 0.24, 0.12, "Held-Out Test Partition (20%)", "9,043 records | TRANSFORM ONLY", fc=GREEN_BG, ec=GREEN_FG, title_size=8.8, body_size=8.0)

    _draw_arrow(ax, (0.47, 0.612), (0.47, 0.528))
    _draw_arrow(ax, (0.342, 0.46), (0.288, 0.46), ls="--", color=SLATE)

    _draw_box(
        ax, 0.66, 0.44, 0.30, 0.42,
        "ColumnTransformer (Fit on Train Only)",
        "Numeric Pipeline (6 cols):\n"
        "  • SimpleImputer(strategy='median')\n"
        "  • StandardScaler: disabled (false)\n\n"
        "Categorical Pipeline (9 cols):\n"
        "  • SimpleImputer(fill='__missing__')\n"
        "  • OneHotEncoder(handle_unknown='ignore')\n\n"
        "Output Dimension: 50 Transformed Features\n"
        "(Zero validation/test statistics leaked)",
        fc=BLUE_LIGHT, ec=NAVY, header_band=True, band_h=0.048, body_size=7.8,
    )

    _draw_box(
        ax, 0.66, 0.08, 0.30, 0.28,
        "Transformed Output Matrices",
        "X_train: (28,934 x 50) -> Search & Refit\n"
        "X_val:   ( 7,234 x 50) -> Rung Score & Threshold\n"
        "X_test:  ( 9,043 x 50) -> Final Single Eval\n\n"
        "Verified by AC-1 & AC-3 in acceptance.py",
        fc=GRAY_LIGHT, ec=NAVY, header_band=True, band_h=0.048, body_size=7.8,
    )

    _draw_arrow(ax, (0.598, 0.46), (0.652, 0.60), label="fit_transform")
    _draw_arrow(ax, (0.598, 0.30), (0.652, 0.26), label="transform")
    _draw_arrow(ax, (0.598, 0.14), (0.652, 0.18), label="transform")
    _draw_arrow(ax, (0.81, 0.432), (0.81, 0.368))

    _save_fig(fig, "figure_4_4")


# ---------------------------------------------------------------------------
# Figure 6.1 - Verification and Acceptance Evidence Flow
# ---------------------------------------------------------------------------
def generate_figure_6_1() -> None:
    fig, ax = _setup_canvas(
        "Figure 6.1: Verification and Acceptance Evidence Flow",
        "Clear Separation Between Passed Verification Suites (AC-1..4, NT-1..6, 129/129 Tests) and KPI Outcomes (KPI-1 FAIL)",
        figsize=(13.2, 7.2),
    )

    _draw_box(
        ax, 0.03, 0.54, 0.26, 0.32,
        "Automated Pytest Suite",
        "tests/ (20+ test modules)\n"
        "Result: 129 / 129 PASSED (31.99 s)\n\n"
        "Covers:\n"
        "  • Data, Split & Preprocessing\n"
        "  • Successive Halving & Pareto\n"
        "  • REST API & SQLite DB\n"
        "  • Failure & Boundary Injection",
        fc=GREEN_BG, ec=GREEN_FG, header_band=True, band_h=0.048, body_size=7.8,
    )
    _draw_box(
        ax, 0.03, 0.12, 0.26, 0.34,
        "Acceptance & Negative Harness",
        "scripts/run_acceptance.py\n"
        "src/experiments/acceptance.py\n\n"
        "Persists Audit Evidence:\n"
        "  • results/acceptance/\n    acceptance_report.json\n"
        "  • results/experiments.db\n    (acceptance_records table)",
        fc=BLUE_LIGHT, ec=NAVY, header_band=True, band_h=0.048, body_size=7.8,
    )
    _draw_arrow(ax, (0.16, 0.532), (0.16, 0.468))

    _draw_box(
        ax, 0.34, 0.52, 0.31, 0.34,
        "Acceptance Criteria: AC-1 to AC-4 [PASS]",
        "AC-1 [PASS]: Disjoint 64/16/20 split (0 overlap)\n"
        "AC-2 [PASS]: Hard-constraint abstention verified\n"
        "AC-3 [PASS]: 'duration' excluded; 50 features;\n"
        "             5 condition-wise test slices\n"
        "AC-4 [PASS]: Frozen Python 3.12.14, sklearn 1.7.2,\n"
        "             FLAML 2.7.0, seed=42 envelope",
        fc=GREEN_BG, ec=GREEN_FG, header_band=True, band_h=0.048, title_size=8.6, body_size=7.7,
    )
    _draw_box(
        ax, 0.34, 0.12, 0.31, 0.34,
        "Negative Tests: NT-1 to NT-6 [PASS]",
        "NT-1 [PASS]: Multi-fidelity pruning under budget\n"
        "NT-2 [PASS]: Invalid schema error recovery\n"
        "NT-3 [PASS]: Rejects incomplete inputs\n"
        "NT-4 [PASS]: Custom SH independent of FLAML\n"
        "NT-5 [PASS]: Unequal budget detection check\n"
        "NT-6 [PASS]: TDP energy proxy & cost accounting",
        fc=GREEN_BG, ec=GREEN_FG, header_band=True, band_h=0.048, title_size=8.6, body_size=7.7,
    )
    _draw_arrow(ax, (0.298, 0.36), (0.332, 0.66))
    _draw_arrow(ax, (0.298, 0.26), (0.332, 0.28))

    _draw_box(
        ax, 0.69, 0.63, 0.28, 0.23,
        "KPI-1: Quality Under Budget [FAIL]",
        "Target: >= +5% relative ROC-AUC vs O2\n"
        "Observed: O3 0.79746 vs O2 0.79878 (-0.165%)\n"
        "(vs earlier O2 0.80601: -1.061%)\n"
        "Honest FAIL — trade-off not inflated",
        fc=RED_BG, ec=RED_FG, header_band=True, band_h=0.048, title_size=8.6, body_size=7.7,
    )
    _draw_box(
        ax, 0.69, 0.12, 0.28, 0.45,
        "KPI-2 to KPI-6 Evidence Summary",
        "KPI-2 (Time): 28.7765 s vs 120.050 s\n"
        "  (23.97% of O2; single-run, <30 trials)\n\n"
        "KPI-3 (Regret): 0.0000 finalist regret\n"
        "  within O3 evaluated candidates\n\n"
        "KPI-4 (ECE): 0.01474 <= 0.05 [PASS]\n\n"
        "KPI-5 (Energy): 189.22 J TDP PROXY\n"
        "  (Not measured; O2 energy = null)\n\n"
        "KPI-6 (Stability): Deterministic [PASS]",
        fc=BLUE_PALE, ec=NAVY, header_band=True, band_h=0.048, title_size=8.6, body_size=7.7,
    )
    _draw_arrow(ax, (0.658, 0.68), (0.682, 0.74), color=RED_FG, ls="--")
    _draw_arrow(ax, (0.658, 0.32), (0.682, 0.36), color=NAVY)

    _save_fig(fig, "figure_6_1")


# ---------------------------------------------------------------------------
# Figure 7.1 - O2 and O3 Search Runtime Comparison
# ---------------------------------------------------------------------------
def generate_figure_7_1() -> None:
    fig = plt.figure(figsize=(13.2, 6.1))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.0, 1.18], wspace=0.22)

    # Panel A: Bar chart comparing exact O2 vs O3 runtime
    ax1 = fig.add_subplot(gs[0, 0])
    systems = ["O2 Reference Baseline\n(FLAML AutoML, 15 trials)\n31c450ee", "O3 Proposed Framework\n(Successive Halving, 22 evals)\n0a6a38e4"]
    runtimes = [120.050, 28.7765]
    colors = [BORDER_BLUE, NAVY]

    ax1.bar(systems, runtimes, width=0.45, color=colors, edgecolor=NAVY_DARK, linewidth=1.2)
    ax1.axhline(120.0, color=RED_FG, linestyle="--", linewidth=1.1, label="Configured Search Budget (120.0 s)")

    ax1.text(0, runtimes[0] + 2.5, "120.050 s\n(100.0% of budget)", ha="center", va="bottom",
             fontsize=9.0, fontweight="bold", color=NAVY_DARK)
    ax1.text(1, runtimes[1] + 2.5, "28.7765 s\n(24.0% of O2 | 4.17x faster)", ha="center", va="bottom",
             fontsize=9.0, fontweight="bold", color=NAVY_DARK)

    # Annotate speedup pointing cleanly to the left edge of O3 bar without crossing bar label
    ax1.annotate(
        "76.0% Wall-Clock\nTime Reduction\n(4.17x Speedup)",
        xy=(0.78, 28.7765), xytext=(0.48, 80.0),
        ha="center", va="center", fontsize=8.6, fontweight="bold", color=NAVY_DARK,
        bbox=dict(boxstyle="round,pad=0.35", facecolor=BLUE_LIGHT, edgecolor=NAVY),
        arrowprops=dict(arrowstyle="->", color=NAVY, lw=1.4, connectionstyle="arc3,rad=0.12"),
    )

    ax1.set_ylabel("Wall-Clock Search Runtime (seconds)", fontsize=9.5, fontweight="bold", color=NAVY_DARK)
    ax1.set_ylim(0, 145)
    ax1.set_title("A. Matched-Budget Search Runtime (120s, seed=42)", fontsize=10.3, fontweight="bold", color=NAVY_DARK, pad=10)
    ax1.grid(axis="y", linestyle=":", alpha=0.5, color=GRAY_BORDER)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.legend(loc="upper right", frameon=True, facecolor="#FFFFFF", edgecolor=GRAY_BORDER, fontsize=8.2)

    # Panel B: Companion Trade-Off & Evidence Context
    ax2 = fig.add_subplot(gs[0, 1])
    ax2.set_xlim(0, 1)
    ax2.set_ylim(0, 1)
    ax2.axis("off")
    ax2.set_title("B. Verified Trade-Off Summary (No Measured Energy Claims)", fontsize=10.3, fontweight="bold", color=NAVY_DARK, pad=10)

    _draw_box(
        ax2, 0.02, 0.54, 0.96, 0.38,
        "Directly Measured Performance & Quality Comparison",
        "• O2 Baseline (31c450ee): 120.050 s | 15 trials | Test ROC-AUC = 0.79878\n"
        "• O3 Proposed (0a6a38e4): 28.7765 s | 22 evals | Test ROC-AUC = 0.79746\n"
        "• Runtime Ratio: 28.7765 / 120.050 = 23.97% (4.17x speedup)\n"
        "• ROC-AUC Delta: -0.00132 (-0.165% relative) -> KPI-1 (+5%) is FAIL",
        fc=BLUE_LIGHT, ec=NAVY, header_band=True, band_h=0.075, title_size=8.8, body_size=7.6,
    )

    _draw_box(
        ax2, 0.02, 0.10, 0.96, 0.38,
        "Resource Telemetry & Measurement Boundary",
        "• Wall-clock runtime is directly measured via TelemetryTracker / perf_counter.\n"
        "• Hardware energy counters (RAPL/IPMI) are unsupported on Windows AMD64.\n"
        "• O2 energy is null; O3 reports 189.22 J solely as a TDP CPU proxy estimate.\n"
        "• No measured energy savings or measured carbon reduction are claimed.",
        fc=AMBER_BG, ec=AMBER_FG, header_band=True, band_h=0.075, title_size=8.8, body_size=7.6,
    )

    fig.suptitle(
        "Figure 7.1: O2 and O3 Search Runtime Comparison (Matched 120s Budget, Seed 42)",
        fontsize=13.0, fontweight="bold", color=NAVY_DARK, y=0.99,
    )
    _save_fig(fig, "figure_7_1")


def main() -> None:
    generate_figure_0_1()
    generate_figure_4_1()
    generate_figure_4_2()
    generate_figure_4_3()
    generate_figure_4_4()
    generate_figure_6_1()
    generate_figure_7_1()
    print(f"Generated 7 figures (PNG + SVG) in {OUT_DIR}")


if __name__ == "__main__":
    main()
