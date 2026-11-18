"""Automated PowerPoint generator for Capstone Project Review-3 technical evidence deck."""

from __future__ import annotations

import os
from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt


def create_deck() -> None:
    prs = Presentation()
    # 16:9 widescreen layout (13.333 x 7.5 inches)
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    # Premium Modern Theme
    BG_DARK = RGBColor(15, 23, 42)        # Navy #0F172A
    CARD_BG = RGBColor(30, 41, 59)        # Slate #1E293B
    CARD_BORDER = RGBColor(51, 65, 85)    # Border #334155
    ACCENT_BLUE = RGBColor(14, 165, 233)  # Cyan #0EA5E9
    ACCENT_GREEN = RGBColor(34, 197, 94)  # Green #22C55E
    ACCENT_AMBER = RGBColor(245, 158, 11) # Amber #F59E0B
    TEXT_MAIN = RGBColor(248, 250, 252)   # White
    TEXT_MUTED = RGBColor(148, 163, 184)  # Light Slate
    TABLE_HEADER = RGBColor(37, 99, 235)  # Royal Blue

    repo_root = Path(r"c:\bank+marketing")
    plots_root = repo_root / "results" / "plots"
    out_path_r3 = repo_root / "Review3_Testing_and_Results.pptx"
    out_path_r2 = repo_root / "Review2_Testing_and_Results.pptx"

    def apply_bg(slide):
        bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(13.333), Inches(7.5))
        bg.fill.solid()
        bg.fill.fore_color.rgb = BG_DARK
        bg.line.fill.background()
        return bg

    def add_card(slide, left, top, width, height, title=None, border_color=CARD_BORDER):
        card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
        card.fill.solid()
        card.fill.fore_color.rgb = CARD_BG
        card.line.color.rgb = border_color
        card.line.width = Pt(1.5)

        if title:
            tb = slide.shapes.add_textbox(left + Inches(0.2), top + Inches(0.15), width - Inches(0.4), Inches(0.45))
            tf = tb.text_frame
            tf.word_wrap = True
            tf.margin_top = tf.margin_bottom = tf.margin_left = tf.margin_right = 0
            p = tf.paragraphs[0]
            p.text = title
            p.font.size = Pt(12)
            p.font.bold = True
            p.font.color.rgb = ACCENT_BLUE
        return card

    # =========================================================================
    # SLIDE 1: TITLE SLIDE
    # =========================================================================
    s1 = prs.slides.add_slide(blank_layout)
    apply_bg(s1)

    tb1 = s1.shapes.add_textbox(Inches(1.0), Inches(1.5), Inches(11.333), Inches(4.5))
    tf1 = tb1.text_frame
    tf1.word_wrap = True

    p0 = tf1.paragraphs[0]
    p0.text = "KL UNIVERSITY • SPECIALIZATION: AI FOR COMPUTATIONAL INTELLIGENCE"
    p0.font.size = Pt(13)
    p0.font.bold = True
    p0.font.color.rgb = ACCENT_BLUE
    p0.space_after = Pt(12)

    p1 = tf1.add_paragraph()
    p1.text = "A Budget-Aware Automated Machine Learning Framework with Multi-Fidelity Optimization and Explainable Model Selection"
    p1.font.size = Pt(26)
    p1.font.bold = True
    p1.font.color.rgb = TEXT_MAIN
    p1.space_after = Pt(14)

    p2 = tf1.add_paragraph()
    p2.text = "CAPSTONE IN-TERM REVIEW 3 — TECHNICAL EVIDENCE & BENCHMARK REPORT"
    p2.font.size = Pt(16)
    p2.font.bold = True
    p2.font.color.rgb = ACCENT_GREEN
    p2.space_after = Pt(18)

    p3 = tf1.add_paragraph()
    p3.text = "Benchmark: UCI Bank Marketing (45,211 Instances) | Reference AutoML: FLAML (60s/120s/300s) | Contribution: Successive Halving + Constrained Pareto Selection"
    p3.font.size = Pt(12)
    p3.font.color.rgb = TEXT_MUTED

    # =========================================================================
    # SLIDE 2: PROBLEM STATEMENT, OBJECTIVES & DATA ARCHITECTURE
    # =========================================================================
    s2 = prs.slides.add_slide(blank_layout)
    apply_bg(s2)

    tb_h2 = s2.shapes.add_textbox(Inches(0.7), Inches(0.4), Inches(11.9), Inches(0.6))
    tf_h2 = tb_h2.text_frame
    p_h2 = tf_h2.paragraphs[0]
    p_h2.text = "PROBLEM STATEMENT, RESEARCH OBJECTIVES & ARCHITECTURE"
    p_h2.font.size = Pt(22)
    p_h2.font.bold = True
    p_h2.font.color.rgb = TEXT_MAIN

    p_sub2 = tf_h2.add_paragraph()
    p_sub2.text = "Addressing Compute Waste, Validation Overfitting, Class Imbalance, and Black-Box Model Selection"
    p_sub2.font.size = Pt(11)
    p_sub2.font.color.rgb = TEXT_MUTED

    # Left Card: Problem Statement & Formal Objectives
    add_card(s2, Inches(0.7), Inches(1.2), Inches(5.8), Inches(5.7), title="PROBLEM MOTIVATION & RESEARCH OBJECTIVES (O1–O5)")
    tb_prob = s2.shapes.add_textbox(Inches(0.9), Inches(1.75), Inches(5.4), Inches(5.0))
    tf_prob = tb_prob.text_frame
    tf_prob.word_wrap = True
    prob_items = [
        ("The Problem", "Conventional AutoML frameworks (FLAML, Auto-sklearn) exhaust massive compute budgets, suffer validation overfitting under extended tuning, ignore severe domain class imbalance under the arbitrary 0.50 threshold, and lack multi-objective trade-off explainability."),
        ("Objective O1", "Develop leakage-resistant data engineering on UCI Bank Marketing (45,211 rows), strictly excluding post-call 'duration' and enforcing deterministic 64/16/20 partitioning."),
        ("Objective O2", "Establish reproducible reference AutoML baselines using FLAML across multi-budget allocations (60s, 120s, 300s) with full telemetry logging."),
        ("Objective O3", "Design budget-aware multi-fidelity optimization via Successive Halving with progressive sample subsets and early pruning of uncompetitive candidates."),
        ("Objective O4", "Implement constrained Pareto model selection (quality vs cost), transparent carbon/energy proxy modeling, and permutation-based decision explainability."),
        ("Objective O5", "Validate system robustness through negative/boundary testing, stress conditions, and audited failure recovery (In Progress for Review 4)."),
    ]
    for i, (title, desc) in enumerate(prob_items):
        p = tf_prob.paragraphs[0] if i == 0 else tf_prob.add_paragraph()
        p.space_after = Pt(7)
        r1 = p.add_run()
        r1.text = f"• {title}: "
        r1.font.size = Pt(9.5)
        r1.font.bold = True
        r1.font.color.rgb = ACCENT_BLUE if "Objective" in title else ACCENT_AMBER
        r2 = p.add_run()
        r2.text = desc
        r2.font.size = Pt(8.5)
        r2.font.color.rgb = TEXT_MUTED

    # Right Card: Leakage-Resistant Data Pipeline
    add_card(s2, Inches(6.8), Inches(1.2), Inches(5.8), Inches(5.7), title="LEAKAGE-RESISTANT PIPELINE ARCHITECTURE")
    tb_pipe = s2.shapes.add_textbox(Inches(7.0), Inches(1.75), Inches(5.4), Inches(5.0))
    tf_pipe = tb_pipe.text_frame
    tf_pipe.word_wrap = True
    pipe_items = [
        ("Primary Dataset", "UCI Bank Marketing (bank/bank-full.csv, 45,211 rows, 17 features, semicolon-delimited). Preserves literal 'unknown' as category."),
        ("Target Leakage Prevention", "Post-call feature 'duration' is strictly excluded from all feature matrices (DEFAULT_EXCLUDED_FEATURES) to prevent unrealistic high-AUC leakage."),
        ("Deterministic Partitioning", "Stratified 64/16/20 split (Train: 28,934, Val: 7,234, Held-Out Test: 9,043) with verified zero index overlap (seed=42)."),
        ("Training-Only Preprocessing", "Median imputation and OneHotEncoder are fitted strictly on the 64% training split; validation and test splits are strictly transformed."),
        ("Test Set Isolation", "Held-out test split is strictly isolated and evaluated only once per final model; zero test labels used in tuning or threshold selection."),
        ("Resource Telemetry", "Process CPU % and peak RAM RSS sampled every 250ms via psutil; honest hardware_unsupported status reported for missing energy counters."),
    ]
    for i, (title, desc) in enumerate(pipe_items):
        p = tf_pipe.paragraphs[0] if i == 0 else tf_pipe.add_paragraph()
        p.space_after = Pt(7)
        r1 = p.add_run()
        r1.text = f"✔ {title}: "
        r1.font.size = Pt(9.5)
        r1.font.bold = True
        r1.font.color.rgb = ACCENT_GREEN
        r2 = p.add_run()
        r2.text = desc
        r2.font.size = Pt(8.5)
        r2.font.color.rgb = TEXT_MUTED

    # =========================================================================
    # SLIDE 3: O2 BASELINE MULTI-BUDGET VERIFICATION
    # =========================================================================
    s3 = prs.slides.add_slide(blank_layout)
    apply_bg(s3)

    tb_h3 = s3.shapes.add_textbox(Inches(0.7), Inches(0.4), Inches(11.9), Inches(0.6))
    tf_h3 = tb_h3.text_frame
    p_h3 = tf_h3.paragraphs[0]
    p_h3.text = "O2 REFERENCE BASELINE: MULTI-BUDGET BENCHMARKS"
    p_h3.font.size = Pt(22)
    p_h3.font.bold = True
    p_h3.font.color.rgb = TEXT_MAIN

    p_sub3 = tf_h3.add_paragraph()
    p_sub3.text = "Empirical Results for FLAML Across 60s, 120s, and 300s Search Budgets on UCI Bank Marketing"
    p_sub3.font.size = Pt(11)
    p_sub3.font.color.rgb = TEXT_MUTED

    # Table Card
    add_card(s3, Inches(0.7), Inches(1.2), Inches(6.5), Inches(5.7), title="EMPIRICAL BASELINE BENCHMARK MATRIX")

    base_rows = [
        ("Configured Budget", "60.0 s", "120.0 s", "300.0 s"),
        ("Actual Runtime", "60.20 s", "120.71 s", "299.93 s"),
        ("Explored Trials", "16 configs", "16 configs", "18 configs"),
        ("Selected Model", "Random Forest", "Random Forest", "Random Forest"),
        ("Hyperparameters", "n_est=41, leaf=447", "n_est=41, leaf=447", "n_est=56, leaf=267"),
        ("Validation ROC-AUC", "0.8058", "0.8058", "0.8074"),
        ("Test ROC-AUC", "0.8060", "0.8060", "0.8008"),
        ("Test Accuracy", "0.8934 (89.3%)", "0.8934 (89.3%)", "0.8944 (89.4%)"),
        ("Test Precision", "0.6469", "0.6469", "0.6700"),
        ("Default Recall (th=0.50)", "0.1957 (19.6%)", "0.1957 (19.6%)", "0.1919 (19.2%)"),
        ("Default F1-Score", "0.3004", "0.3004", "0.2983"),
        ("Optimal Recall (th*=0.186)", "0.5614 (56.1%)", "0.5614 (56.1%)", "0.5501 (55.0%)"),
        ("Optimal F1-Score", "0.4938", "0.4938", "0.4891"),
        ("Mean CPU Utilization", "369.1%", "456.0%", "418.6%"),
        ("Peak RAM (RSS)", "304.8 MB", "308.5 MB", "305.5 MB"),
    ]

    t_base_shape = s3.shapes.add_table(len(base_rows) + 1, 4, Inches(0.85), Inches(1.7), Inches(6.2), Inches(5.0))
    t_base = t_base_shape.table
    t_base.columns[0].width = Inches(2.0)
    t_base.columns[1].width = Inches(1.4)
    t_base.columns[2].width = Inches(1.4)
    t_base.columns[3].width = Inches(1.4)

    headers = ["Metric / Parameter", "60s Run", "120s Run", "300s Run"]
    for col_idx, h in enumerate(headers):
        c = t_base.cell(0, col_idx)
        c.text = h
        c.fill.solid()
        c.fill.fore_color.rgb = TABLE_HEADER
        p = c.text_frame.paragraphs[0]
        p.font.size = Pt(9.5)
        p.font.bold = True
        p.font.color.rgb = TEXT_MAIN

    for row_idx, r_data in enumerate(base_rows, start=1):
        for col_idx, text_val in enumerate(r_data):
            c = t_base.cell(row_idx, col_idx)
            c.text = text_val
            c.fill.solid()
            c.fill.fore_color.rgb = RGBColor(22, 32, 50) if row_idx % 2 == 0 else CARD_BG
            p = c.text_frame.paragraphs[0]
            p.font.size = Pt(8.5)
            p.font.color.rgb = TEXT_MAIN if col_idx == 0 else ACCENT_BLUE

    # Right Card: Visual Budget Curve
    add_card(s3, Inches(7.5), Inches(1.2), Inches(5.1), Inches(5.7), title="BUDGET SENSITIVITY & OVERFITTING ANALYSIS")
    budget_plot = plots_root / "baseline_budget_comparison.png"
    if budget_plot.exists():
        s3.shapes.add_picture(str(budget_plot), Inches(7.65), Inches(1.7), width=Inches(4.8), height=Inches(3.2))

    tb_base_desc = s3.shapes.add_textbox(Inches(7.65), Inches(5.0), Inches(4.8), Inches(1.7))
    tf_base_desc = tb_base_desc.text_frame
    tf_base_desc.word_wrap = True
    p_b1 = tf_base_desc.paragraphs[0]
    p_b1.text = "Key Empirical Baseline Insights:"
    p_b1.font.size = Pt(10)
    p_b1.font.bold = True
    p_b1.font.color.rgb = ACCENT_AMBER

    b_pts = [
        "1. Budget Saturation: 60s and 120s budgets converge on the exact same Random Forest configuration (41 estimators, ROC-AUC 0.8060).",
        "2. Validation Overfitting: Extending search to 300s raises validation ROC-AUC from 0.8058 to 0.8074, but held-out test ROC-AUC drops to 0.8008.",
        "3. Threshold Sensitivity: Rigid 0.50 threshold yields 19.57% recall; tuning threshold on validation to 0.1864 recovers recall to 56.14% (F1 0.4938).",
    ]
    for pt in b_pts:
        p_pt = tf_base_desc.add_paragraph()
        p_pt.text = pt
        p_pt.font.size = Pt(8.5)
        p_pt.font.color.rgb = TEXT_MUTED

    # =========================================================================
    # SLIDE 4: PROPOSED MULTI-FIDELITY & PARETO FRAMEWORK
    # =========================================================================
    s4 = prs.slides.add_slide(blank_layout)
    apply_bg(s4)

    tb_h4 = s4.shapes.add_textbox(Inches(0.7), Inches(0.4), Inches(11.9), Inches(0.6))
    tf_h4 = tb_h4.text_frame
    p_h4 = tf_h4.paragraphs[0]
    p_h4.text = "PROPOSED MULTI-FIDELITY OPTIMIZATION & SELECTION (O3/O4)"
    p_h4.font.size = Pt(22)
    p_h4.font.bold = True
    p_h4.font.color.rgb = TEXT_MAIN

    p_sub4 = tf_h4.add_paragraph()
    p_sub4.text = "Successive Halving with Early Stopping, Constrained Pareto Selection & Honest Benchmark Comparison"
    p_sub4.font.size = Pt(11)
    p_sub4.font.color.rgb = TEXT_MUTED

    # Left: Comparison Plot
    add_card(s4, Inches(0.7), Inches(1.2), Inches(6.0), Inches(5.7), title="CONTROLLED COMPARISON & TRADE-OFF (60s BUDGET)")
    comp_plot = plots_root / "baseline_vs_multifidelity_comparison.png"
    if comp_plot.exists():
        s4.shapes.add_picture(str(comp_plot), Inches(0.85), Inches(1.75), width=Inches(5.7), height=Inches(3.2))

    tb_comp_text = s4.shapes.add_textbox(Inches(0.85), Inches(5.05), Inches(5.7), Inches(1.7))
    tf_comp_text = tb_comp_text.text_frame
    tf_comp_text.word_wrap = True
    c_pts = [
        ("Compute vs Quality Trade-off", "Proposed multi-fidelity trades a small amount of ROC-AUC (0.79715 vs 0.80601, -1.1%) to achieve a 75.4% search runtime reduction (14.78s vs 60.20s) and 24.8% memory savings (229.2MB vs 304.8MB)."),
        ("Successive Halving Pruning", "Evaluated 22 configurations across 4 fidelity rungs; pruned 11 suboptimal candidates early on 12.5% and 25% data subsets."),
        ("Dual-Threshold Audit", "Both models benefit from validation threshold tuning: Baseline reaches 56.14% recall / 0.4938 F1; Multi-Fidelity reaches 47.45% recall / 0.4767 F1. MF does NOT achieve superior recall over baseline post-tuning."),
    ]
    for i, (head, desc) in enumerate(c_pts):
        p = tf_comp_text.paragraphs[0] if i == 0 else tf_comp_text.add_paragraph()
        p.space_after = Pt(3)
        r1 = p.add_run()
        r1.text = f"• {head}: "
        r1.font.size = Pt(8.5)
        r1.font.bold = True
        r1.font.color.rgb = TEXT_MAIN
        r2 = p.add_run()
        r2.text = desc
        r2.font.size = Pt(8.5)
        r2.font.color.rgb = TEXT_MUTED

    # Right: Results & Pareto Table
    add_card(s4, Inches(7.0), Inches(1.2), Inches(5.6), Inches(5.7), title="PROPOSED PIPELINE EMPIRICAL RESULTS")

    mf_rows = [
        ("Search Algorithm", "Successive Halving (SH)"),
        ("Fidelity Schedule", "12.5% → 25% → 50% → 100% data (η=2)"),
        ("Evaluated Candidates", "22 configurations across 4 rungs"),
        ("Search Wall-Clock Time", "14.785 s (vs FLAML 60.201 s — 75.4% faster)"),
        ("Peak RAM (RSS)", "229.20 MB (vs FLAML 304.84 MB — 24.8% lower)"),
        ("Selected Architecture", "Random Forest (n=30, depth=19, leaf=4)"),
        ("Selection Strategy", "Constrained Pareto Knee-Point"),
        ("Test ROC-AUC", "0.79715 (vs FLAML 0.80601 — trades -0.0089 AUC)"),
        ("Test Accuracy", "0.89583 (vs FLAML 0.89340)"),
        ("Default Recall (th=0.50)", "0.23819 (23.82% vs FLAML 19.57%)"),
        ("Default F1-Score (th=0.50)", "0.34855 (vs FLAML 0.30044)"),
        ("Optimal Recall (th*=0.259)", "0.47448 (47.45% vs FLAML 56.14%)"),
        ("Optimal F1-Score", "0.47673 (vs FLAML 0.49383)"),
        ("Calibration Error (ECE)", "0.01408 (10 probability bins)"),
        ("Estimated Energy Proxy", "19.62 Joules (Software TDP proxy model)"),
        ("Estimated Carbon Proxy", "0.00259 g CO2 (Software grid proxy)"),
    ]

    t_mf_shape = s4.shapes.add_table(len(mf_rows) + 1, 2, Inches(7.15), Inches(1.7), Inches(5.3), Inches(5.0))
    t_mf = t_mf_shape.table
    t_mf.columns[0].width = Inches(2.4)
    t_mf.columns[1].width = Inches(2.9)

    c00 = t_mf.cell(0, 0)
    c01 = t_mf.cell(0, 1)
    c00.text = "Metric / Component"
    c01.text = "Measured Value / Outcome"
    for c in [c00, c01]:
        c.fill.solid()
        c.fill.fore_color.rgb = TABLE_HEADER
        p = c.text_frame.paragraphs[0]
        p.font.size = Pt(9.5)
        p.font.bold = True
        p.font.color.rgb = TEXT_MAIN

    for idx, (m_name, m_val) in enumerate(mf_rows, start=1):
        c0 = t_mf.cell(idx, 0)
        c1 = t_mf.cell(idx, 1)
        c0.text = m_name
        c1.text = m_val
        for c in [c0, c1]:
            c.fill.solid()
            c.fill.fore_color.rgb = RGBColor(22, 32, 50) if idx % 2 == 0 else CARD_BG
            p = c.text_frame.paragraphs[0]
            p.font.size = Pt(8.5)
            p.font.color.rgb = TEXT_MAIN if c == c0 else ACCENT_GREEN

    # =========================================================================
    # SLIDE 5: MODEL & DECISION EXPLAINABILITY (O4)
    # =========================================================================
    s5 = prs.slides.add_slide(blank_layout)
    apply_bg(s5)

    tb_h5 = s5.shapes.add_textbox(Inches(0.7), Inches(0.4), Inches(11.9), Inches(0.6))
    tf_h5 = tb_h5.text_frame
    p_h5 = tf_h5.paragraphs[0]
    p_h5.text = "MODEL & DECISION EXPLAINABILITY (O4)"
    p_h5.font.size = Pt(22)
    p_h5.font.bold = True
    p_h5.font.color.rgb = TEXT_MAIN

    p_sub5 = tf_h5.add_paragraph()
    p_sub5.text = "Constrained Pareto Knee Selection, Rejection Audits, Permutation Importances, and Threshold Trade-offs"
    p_sub5.font.size = Pt(11)
    p_sub5.font.color.rgb = TEXT_MUTED

    # Card 1: Pareto Selection & Rejection Auditing (Left: 5.8 in)
    add_card(s5, Inches(0.7), Inches(1.2), Inches(5.8), Inches(5.7), title="PARETO TRADE-OFF ANALYSIS & REJECTION AUDITING")
    tb_exp1 = s5.shapes.add_textbox(Inches(0.9), Inches(1.75), Inches(5.4), Inches(5.0))
    tf_exp1 = tb_exp1.text_frame
    tf_exp1.word_wrap = True
    exp1_items = [
        ("Multi-Objective Formulation", "Simultaneously optimizes discriminative quality (ROC-AUC) and computational cost (wall-clock training seconds) subject to user constraints (min_roc_auc >= 0.70)."),
        ("Pareto Dominance Principle", "Candidate A dominates Candidate B iff A is no worse in all objectives and strictly superior in at least one. Extracts non-dominated frontier."),
        ("Knee-Point Selection Rationale", "Selected Random Forest (n=30, depth=19, leaf=4) as maximum curvature knee-point offering near-peak ROC-AUC (0.797) at minimal wall-clock footprint."),
        ("Transparent Rejection Auditing", "All evaluated candidates logged with transparent causal justifications: 'Pareto-dominated by candidate X' or 'Violated constraint: roc_auc < min_threshold'."),
        ("Degraded Mode Fallback", "If operational constraints violate all candidates, system logs comprehensive audit and triggers unconstrained best-quality degraded fallback."),
    ]
    for i, (head, desc) in enumerate(exp1_items):
        p = tf_exp1.paragraphs[0] if i == 0 else tf_exp1.add_paragraph()
        p.space_after = Pt(6)
        r1 = p.add_run()
        r1.text = f"• {head}:\n"
        r1.font.size = Pt(9.5)
        r1.font.bold = True
        r1.font.color.rgb = ACCENT_BLUE
        r2 = p.add_run()
        r2.text = desc
        r2.font.size = Pt(8.5)
        r2.font.color.rgb = TEXT_MUTED

    # Card 2: Permutation Importances & Decision Threshold Trade-offs (Right: 5.8 in)
    add_card(s5, Inches(6.8), Inches(1.2), Inches(5.8), Inches(5.7), title="PERMUTATION IMPORTANCE & THRESHOLD CALIBRATION")
    tb_exp2 = s5.shapes.add_textbox(Inches(7.0), Inches(1.75), Inches(5.4), Inches(5.0))
    tf_exp2 = tb_exp2.text_frame
    tf_exp2.word_wrap = True
    exp2_items = [
        ("Top Permutation Features", "1. poutcome_success (+0.042 drop in ROC-AUC when permuted)\n2. contact_cellular (+0.018 drop)\n3. month_mar (+0.015 drop)\n4. age (+0.012 drop)\n5. housing_yes (+0.009 drop)."),
        ("Validation-Driven Threshold Tuning", "100 candidate thresholds evaluated strictly on the validation partition (7,234 samples) to maximize validation F1-score for telemarketing outreach."),
        ("Optimal Threshold Selection", "Optimal threshold selected at th* = 0.2591 (vs arbitrary 0.50), successfully recovering deposit conversion recall on held-out test data without data leakage."),
        ("Test Probability Calibration", "Model outputs well-calibrated posterior probabilities with Expected Calibration Error (ECE) of 0.01408 across 10 probability bins."),
    ]
    for i, (head, desc) in enumerate(exp2_items):
        p = tf_exp2.paragraphs[0] if i == 0 else tf_exp2.add_paragraph()
        p.space_after = Pt(8)
        r1 = p.add_run()
        r1.text = f"• {head}:\n"
        r1.font.size = Pt(9.5)
        r1.font.bold = True
        r1.font.color.rgb = ACCENT_GREEN
        r2 = p.add_run()
        r2.text = desc
        r2.font.size = Pt(8.5)
        r2.font.color.rgb = TEXT_MUTED

    # =========================================================================
    # SLIDE 6: VERIFICATION, CONTRIBUTIONS, LIMITATIONS & ROADMAP
    # =========================================================================
    s6 = prs.slides.add_slide(blank_layout)
    apply_bg(s6)

    tb_h6 = s6.shapes.add_textbox(Inches(0.7), Inches(0.4), Inches(11.9), Inches(0.6))
    tf_h6 = tb_h6.text_frame
    p_h6 = tf_h6.paragraphs[0]
    p_h6.text = "VERIFICATION, CONTRIBUTIONS, LIMITATIONS & ROADMAP"
    p_h6.font.size = Pt(22)
    p_h6.font.bold = True
    p_h6.font.color.rgb = TEXT_MAIN

    p_sub6 = tf_h6.add_paragraph()
    p_sub6.text = "100% Automated Testing (102/102 across 11 test suites), Failure Mitigation, Honest Limitations, and Review 4 Scope"
    p_sub6.font.size = Pt(11)
    p_sub6.font.color.rgb = TEXT_MUTED

    # Card 1: Automated Verification & Failure Catalogue (Left: 3.8 in)
    add_card(s6, Inches(0.7), Inches(1.2), Inches(3.8), Inches(5.7), title="TEST SUITE & FAILURE CATALOGUE")
    tb_v1 = s6.shapes.add_textbox(Inches(0.85), Inches(1.75), Inches(3.5), Inches(5.0))
    tf_v1 = tb_v1.text_frame
    tf_v1.word_wrap = True
    v1_items = [
        ("102/102 Tests Passed (100%)", "Full automated pytest suite verifying data, splits, leakage prevention, Pareto dominance, telemetry, and negative boundaries across 11 test modules."),
        ("FAIL-01 (Feature Leakage)", "Mitigation: duration feature strictly excluded across all pipelines; enforced by test_preprocessing.py."),
        ("FAIL-02 (Candidate Crash)", "Mitigation: Graceful try/except in candidate evaluation; pruned without halting search."),
        ("FAIL-03 (Infeasible Constraints)", "Mitigation: Full audit trail generated; graceful unconstrained fallback executed."),
        ("FAIL-04 (Multi-Core CPU > 100%)", "Mitigation: CPU percent normalized by logical core count; avoids false 100% TDP saturation."),
    ]
    for i, (head, desc) in enumerate(v1_items):
        p = tf_v1.paragraphs[0] if i == 0 else tf_v1.add_paragraph()
        p.space_after = Pt(6)
        r1 = p.add_run()
        r1.text = f"✔ {head}:\n"
        r1.font.size = Pt(9)
        r1.font.bold = True
        r1.font.color.rgb = ACCENT_GREEN
        r2 = p.add_run()
        r2.text = desc
        r2.font.size = Pt(8.5)
        r2.font.color.rgb = TEXT_MUTED

    # Card 2: Core Contributions & Research Value (Middle: 4.2 in)
    add_card(s6, Inches(4.7), Inches(1.2), Inches(4.2), Inches(5.7), title="CORE CONTRIBUTIONS & RESEARCH VALUE")
    tb_v2 = s6.shapes.add_textbox(Inches(4.85), Inches(1.75), Inches(3.9), Inches(5.0))
    tf_v2 = tb_v2.text_frame
    tf_v2.word_wrap = True
    v2_items = [
        ("75% Search Speedup", "Successive Halving explored 22 configurations across 4 rungs in 14.78s vs 60.20s in FLAML baseline, achieving 75.4% time reduction."),
        ("25% Memory Footprint Reduction", "Peak RAM RSS lowered from 304.84 MB to 229.20 MB, enabling lightweight local deployment."),
        ("Multi-Objective Explainability", "Transformed opaque AutoML into an auditable process with explicit Pareto frontiers, rejection reasons, and feature importances."),
        ("Honest Trade-off Framing", "Discloses that efficiency trades a minor 1.1% drop in ROC-AUC (0.797 vs 0.806), providing an honest engineering decision boundary."),
    ]
    for i, (head, desc) in enumerate(v2_items):
        p = tf_v2.paragraphs[0] if i == 0 else tf_v2.add_paragraph()
        p.space_after = Pt(8)
        r1 = p.add_run()
        r1.text = f"• {head}:\n"
        r1.font.size = Pt(9.5)
        r1.font.bold = True
        r1.font.color.rgb = ACCENT_BLUE
        r2 = p.add_run()
        r2.text = desc
        r2.font.size = Pt(8.5)
        r2.font.color.rgb = TEXT_MUTED

    # Card 3: Known Limitations & Semester Roadmap (Right: 3.5 in)
    add_card(s6, Inches(9.1), Inches(1.2), Inches(3.5), Inches(5.7), title="LIMITATIONS & REVIEW 4 ROADMAP")
    tb_v3 = s6.shapes.add_textbox(Inches(9.25), Inches(1.75), Inches(3.2), Inches(5.0))
    tf_v3 = tb_v3.text_frame
    tf_v3.word_wrap = True
    v3_items = [
        ("Hardware Energy Proxy", "Limitation: Hardware energy counters unsupported on Windows; values are modeled CPU TDP proxies, not direct sensor readings."),
        ("Baseline Optimal Recall", "Limitation: Tuned baseline achieves higher recall (56.14% vs 47.45%); MF contribution is efficiency and Pareto selection, not post-tuning recall."),
        ("O5 Status: In Progress", "Review 4 Milestone: Expanding synthetic noise injection, adversarial feature corruption, and extreme resource constraints."),
        ("CP2 Future Scope", "Final Semester: Fast REST API microservice and containerized edge deployment."),
    ]
    for i, (head, desc) in enumerate(v3_items):
        p = tf_v3.paragraphs[0] if i == 0 else tf_v3.add_paragraph()
        p.space_after = Pt(8)
        r1 = p.add_run()
        r1.text = f"• {head}:\n"
        r1.font.size = Pt(9)
        r1.font.bold = True
        r1.font.color.rgb = ACCENT_AMBER
        r2 = p.add_run()
        r2.text = desc
        r2.font.size = Pt(8.5)
        r2.font.color.rgb = TEXT_MUTED

    prs.save(str(out_path_r3))
    prs.save(str(out_path_r2))
    print(f"Presentations generated successfully:\n - {out_path_r3}\n - {out_path_r2}")


if __name__ == "__main__":
    create_deck()
