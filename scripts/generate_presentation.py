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
    plots_dir_base = repo_root / "results" / "plots" / "o2_flaml_20260921T072120Z_24f74c59"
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
    p3.text = "Benchmark: UCI Bank Marketing (45,211 Instances) | Reference AutoML: FLAML (60s/120s/300s) | Contribution: Successive Halving + Pareto Selection"
    p3.font.size = Pt(12)
    p3.font.color.rgb = TEXT_MUTED

    # =========================================================================
    # SLIDE 2: ARCHITECTURE & AUTOMATED TESTING SUITE
    # =========================================================================
    s2 = prs.slides.add_slide(blank_layout)
    apply_bg(s2)

    tb_h2 = s2.shapes.add_textbox(Inches(0.7), Inches(0.4), Inches(11.9), Inches(0.6))
    tf_h2 = tb_h2.text_frame
    p_h2 = tf_h2.paragraphs[0]
    p_h2.text = "ARCHITECTURE & AUTOMATED VERIFICATION SUITE"
    p_h2.font.size = Pt(22)
    p_h2.font.bold = True
    p_h2.font.color.rgb = TEXT_MAIN

    p_sub2 = tf_h2.add_paragraph()
    p_sub2.text = "Leakage-Resistant Engineering, Deterministic Partitioning, and 100% Automated Test Pass Rate"
    p_sub2.font.size = Pt(11)
    p_sub2.font.color.rgb = TEXT_MUTED

    # Left Card: Pipeline Architecture & Leakage Prevention
    add_card(s2, Inches(0.7), Inches(1.2), Inches(5.8), Inches(5.7), title="ENGINEERING PRINCIPLES & DATA PIPELINE")
    tb_pipe = s2.shapes.add_textbox(Inches(0.9), Inches(1.75), Inches(5.4), Inches(5.0))
    tf_pipe = tb_pipe.text_frame
    tf_pipe.word_wrap = True
    pipe_items = [
        ("Primary Dataset", "UCI Bank Marketing (bank/bank-full.csv, 45,211 rows, 17 features, semicolon-delimited)."),
        ("Target Leakage Prevention", "Post-call feature 'duration' strictly excluded from all training and feature spaces (DEFAULT_EXCLUDED_FEATURES)."),
        ("Deterministic Partitioning", "Stratified 64/16/20 split (Train: 28,934, Val: 7,234, Held-Out Test: 9,043) with verified zero index overlap."),
        ("Training-Only Preprocessing", "Median imputation and OneHotEncoder are fitted strictly on the 64% training partition; validation and test splits are strictly transformed."),
        ("Test Set Isolation", "Held-out test split is completely isolated from all hyperparameter search, candidate tuning, and threshold selection."),
        ("Resource Telemetry", "Process CPU % and peak RAM RSS sampled every 250ms; honest unsupported hardware energy reporting."),
    ]
    for i, (title, desc) in enumerate(pipe_items):
        p = tf_pipe.paragraphs[0] if i == 0 else tf_pipe.add_paragraph()
        p.space_after = Pt(8)
        r1 = p.add_run()
        r1.text = f"• {title}: "
        r1.font.size = Pt(9.5)
        r1.font.bold = True
        r1.font.color.rgb = TEXT_MAIN
        r2 = p.add_run()
        r2.text = desc
        r2.font.size = Pt(9)
        r2.font.color.rgb = TEXT_MUTED

    # Right Card: Automated Test Verification
    add_card(s2, Inches(6.8), Inches(1.2), Inches(5.8), Inches(5.7), title="AUTOMATED VERIFICATION SUITE (36/36 PASSED)")
    tb_test = s2.shapes.add_textbox(Inches(7.0), Inches(1.75), Inches(5.4), Inches(5.0))
    tf_test = tb_test.text_frame
    tf_test.word_wrap = True
    test_suites = [
        ("tests/test_data.py (6 Tests)", "Semicolon parsing, schema validation, domain checks, missing values, string category preservation."),
        ("tests/test_split.py (3 Tests)", "Deterministic 64/16/20 ratios, target exclusion, non-overlapping index assertions."),
        ("tests/test_preprocessing.py (3 Tests)", "ColumnTransformer pipeline, median imputation, 'duration' exclusion, unseen categories."),
        ("tests/test_config.py (4 Tests)", "YAML config validation, split sum constraints, platform and package metadata capture."),
        ("tests/test_telemetry.py (2 Tests)", "Background CPU/RAM sampling and honest unsupported energy abstraction."),
        ("tests/test_metrics.py (5 Tests)", "Accuracy, Precision, Recall, F1, ROC-AUC, PR-AUC, ECE calibration, regret, selection stability."),
        ("tests/test_multifidelity.py (8 Tests)", "Candidate generation, Successive Halving rungs, Early Stopping, Pareto dominance, constraints, threshold tuning."),
        ("tests/test_artifacts.py (4 Tests)", "Joblib persistence, predictions CSV, JSON serializers, diagnostic plots."),
        ("tests/test_baseline.py (1 Test)", "End-to-end integration test of FLAML reference AutoML baseline pipeline."),
    ]
    for i, (head, desc) in enumerate(test_suites):
        p = tf_test.paragraphs[0] if i == 0 else tf_test.add_paragraph()
        p.space_after = Pt(4)
        r1 = p.add_run()
        r1.text = f"✔ {head}: "
        r1.font.size = Pt(9)
        r1.font.bold = True
        r1.font.color.rgb = ACCENT_GREEN
        r2 = p.add_run()
        r2.text = desc
        r2.font.size = Pt(8.5)
        r2.font.color.rgb = TEXT_MUTED

    p_stat = tf_test.add_paragraph()
    p_stat.space_before = Pt(8)
    r_stat = p_stat.add_run()
    r_stat.text = "SUITE STATUS: 36 of 36 Tests Passed (100% Pass Rate in 12.96s)"
    r_stat.font.size = Pt(10.5)
    r_stat.font.bold = True
    r_stat.font.color.rgb = ACCENT_GREEN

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
        ("Test Recall", "0.1957 (19.6%)", "0.1957 (19.6%)", "0.1919 (19.2%)"),
        ("Test F1-Score", "0.3004", "0.3004", "0.2983"),
        ("Calibration (ECE)", "0.0108", "0.0108", "0.0138"),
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
        "3. Imbalance Limitation: Baseline test recall stagnates at ~19.5% across all budgets due to the rigid 0.50 decision threshold.",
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
    p_sub4.text = "Successive Halving with Early Stopping, Constrained Pareto Selection & Recall Optimization"
    p_sub4.font.size = Pt(11)
    p_sub4.font.color.rgb = TEXT_MUTED

    # Left: Comparison Plot
    add_card(s4, Inches(0.7), Inches(1.2), Inches(6.0), Inches(5.7), title="CONTROLLED COMPARISON (60s BUDGET)")
    comp_plot = plots_root / "baseline_vs_multifidelity_comparison.png"
    if comp_plot.exists():
        s4.shapes.add_picture(str(comp_plot), Inches(0.85), Inches(1.75), width=Inches(5.7), height=Inches(3.2))

    tb_comp_text = s4.shapes.add_textbox(Inches(0.85), Inches(5.05), Inches(5.7), Inches(1.7))
    tf_comp_text = tb_comp_text.text_frame
    tf_comp_text.word_wrap = True
    c_pts = [
        ("Successive Halving Efficiency", "Explored 22 evaluations across 4 fidelity rungs in only 14.78s (saving 75% wall-clock budget)."),
        ("Early Stopping Benefit", "Terminated 11 suboptimal candidate models at low fidelity (12.5% and 25% data), focusing resources on top models."),
        ("Recall Resolution", "Threshold optimization on validation split raised positive-class recall from 19.57% to 47.45% (+142% gain) without test leakage."),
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
        ("Search Wall-Clock Time", "14.78 s (Completed early)"),
        ("Selected Architecture", "Random Forest (n=30, depth=19, leaf=4)"),
        ("Selection Strategy", "Constrained Pareto Knee-Point"),
        ("Test ROC-AUC", "0.7972 (Comparable to FLAML 0.8060)"),
        ("Test Accuracy", "0.8958 (89.58% vs FLAML 89.34%)"),
        ("Default Recall (th=0.50)", "0.2382 (23.82%)"),
        ("Optimal Recall (th=0.259)", "0.4745 (47.45% — +142% improvement)"),
        ("Optimal F1-Score", "0.4767 (vs FLAML 0.3004 — +58% improvement)"),
        ("Calibration Error (ECE)", "0.0141 (10 probability bins)"),
        ("Estimated Energy Proxy", "19.62 Joules (CPU TDP model)"),
        ("Estimated Carbon Proxy", "0.00259 g CO2"),
    ]

    t_mf_shape = s4.shapes.add_table(len(mf_rows) + 1, 2, Inches(7.15), Inches(1.7), Inches(5.3), Inches(5.0))
    t_mf = t_mf_shape.table
    t_mf.columns[0].width = Inches(2.5)
    t_mf.columns[1].width = Inches(2.8)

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
    # SLIDE 5: EXPLAINABILITY, FAILURE HANDLING & ROADMAP
    # =========================================================================
    s5 = prs.slides.add_slide(blank_layout)
    apply_bg(s5)

    tb_h5 = s5.shapes.add_textbox(Inches(0.7), Inches(0.4), Inches(11.9), Inches(0.6))
    tf_h5 = tb_h5.text_frame
    p_h5 = tf_h5.paragraphs[0]
    p_h5.text = "EXPLAINABILITY, FAILURE RECOVERY & SEMESTER ROADMAP"
    p_h5.font.size = Pt(22)
    p_h5.font.bold = True
    p_h5.font.color.rgb = TEXT_MAIN

    p_sub5 = tf_h5.add_paragraph()
    p_sub5.text = "Transparent Rejection Audits, Feature Importances, Mitigation Catalogue, and Next Milestones"
    p_sub5.font.size = Pt(11)
    p_sub5.font.color.rgb = TEXT_MUTED

    # Card 1: Explainability & Rejection Audits (Left: 3.8 in)
    add_card(s5, Inches(0.7), Inches(1.2), Inches(3.8), Inches(5.7), title="MODEL & DECISION EXPLAINABILITY")
    tb_exp = s5.shapes.add_textbox(Inches(0.85), Inches(1.75), Inches(3.5), Inches(5.0))
    tf_exp = tb_exp.text_frame
    tf_exp.word_wrap = True
    exp_items = [
        ("Selection Rationale", "Selected knee-point on feasible Pareto frontier balancing ROC-AUC and wall-clock training time."),
        ("Rejection Auditing", "All competing candidates logged with explicit reasons: 'Pareto-dominated' or 'Violated constraint'."),
        ("Top Permutation Features", "1. poutcome_success (+0.042)\n2. contact_cellular (+0.018)\n3. month_mar (+0.015)\n4. age (+0.012)\n5. housing_yes (+0.009)."),
        ("Decision Threshold", "Optimal threshold 0.2591 selected on validation F1 curve; avoids standard 0.50 telemarketing blindspot."),
    ]
    for i, (head, desc) in enumerate(exp_items):
        p = tf_exp.paragraphs[0] if i == 0 else tf_exp.add_paragraph()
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

    # Card 2: Failure Catalogue & Mitigations (Middle: 4.2 in)
    add_card(s5, Inches(4.7), Inches(1.2), Inches(4.2), Inches(5.7), title="FAILURE CATALOGUE & MITIGATIONS")
    tb_fail = s5.shapes.add_textbox(Inches(4.85), Inches(1.75), Inches(3.9), Inches(5.0))
    tf_fail = tb_fail.text_frame
    tf_fail.word_wrap = True
    fail_items = [
        ("FAIL-01 (Feature Leakage)", "Mitigation: duration feature strictly excluded across all pipelines; tested in test_preprocessing.py."),
        ("FAIL-02 (AppLocker Block)", "Mitigation: Windows execution via python -m pytest rather than direct .exe wrapper."),
        ("FAIL-03 (Hardware Energy)", "Mitigation: Honest hardware_unsupported status; transparent CPU TDP proxy model applied."),
        ("FAIL-04 (Candidate Crash)", "Mitigation: Graceful try/except in _evaluate_candidate; pruned without halting search."),
        ("FAIL-05 (Empty Pareto Set)", "Mitigation: Fallback audit logs violation reasons; graceful degraded selection."),
    ]
    for i, (head, desc) in enumerate(fail_items):
        p = tf_fail.paragraphs[0] if i == 0 else tf_fail.add_paragraph()
        p.space_after = Pt(8)
        r1 = p.add_run()
        r1.text = f"✔ {head}:\n"
        r1.font.size = Pt(9.5)
        r1.font.bold = True
        r1.font.color.rgb = ACCENT_AMBER
        r2 = p.add_run()
        r2.text = desc
        r2.font.size = Pt(8.5)
        r2.font.color.rgb = TEXT_MUTED

    # Card 3: Semester Roadmap & Status (Right: 3.5 in)
    add_card(s5, Inches(9.1), Inches(1.2), Inches(3.5), Inches(5.7), title="SEMESTER-WISE ROADMAP (CP1 / CP2)")
    tb_road = s5.shapes.add_textbox(Inches(9.25), Inches(1.75), Inches(3.2), Inches(5.0))
    tf_road = tb_road.text_frame
    tf_road.word_wrap = True
    road_items = [
        ("O1: Data & Leakage Validation", "Completed (Verified Working)", ACCENT_GREEN),
        ("O2: Reference FLAML Baseline", "Completed (60s/120s/300s)", ACCENT_GREEN),
        ("O3: Multi-Fidelity Optimizer", "Completed (Successive Halving)", ACCENT_GREEN),
        ("O4: Constrained Pareto Selection", "Completed (Audited Trade-offs)", ACCENT_GREEN),
        ("O4: Decision Explainability", "Completed (Permutation & Thresh)", ACCENT_GREEN),
        ("O5: Boundary & Injected Stress", "In Progress (Review 4 Milestone)", ACCENT_AMBER),
        ("CP2: Edge Deployment & Web API", "Planned (Final Semester Review)", TEXT_MUTED),
    ]
    for i, (obj, stat, col) in enumerate(road_items):
        p = tf_road.paragraphs[0] if i == 0 else tf_road.add_paragraph()
        p.space_after = Pt(8)
        r1 = p.add_run()
        r1.text = f"• {obj}:\n  Status: "
        r1.font.size = Pt(9)
        r1.font.bold = True
        r1.font.color.rgb = TEXT_MAIN
        r2 = p.add_run()
        r2.text = stat
        r2.font.size = Pt(9)
        r2.font.bold = True
        r2.font.color.rgb = col

    prs.save(str(out_path_r3))
    prs.save(str(out_path_r2))
    print(f"Presentations generated successfully:\n - {out_path_r3}\n - {out_path_r2}")


if __name__ == "__main__":
    create_deck()
