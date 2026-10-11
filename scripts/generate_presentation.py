import os
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

def create_deck():
    prs = Presentation()
    # Set 16:9 widescreen layout (13.333 x 7.5 inches)
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    # Palette
    BG_DARK = RGBColor(15, 23, 42)      # Deep Navy #0F172A
    CARD_BG = RGBColor(30, 41, 59)      # Slate #1E293B
    CARD_BORDER = RGBColor(51, 65, 85)  # Muted Border #334155
    ACCENT_BLUE = RGBColor(14, 165, 233) # Electric Cyan #0EA5E9
    ACCENT_GREEN = RGBColor(34, 197, 94) # Green #22C55E
    TEXT_MAIN = RGBColor(248, 250, 252) # White/Light Slate
    TEXT_MUTED = RGBColor(148, 163, 184)# Muted Gray
    TABLE_HEADER = RGBColor(37, 99, 235)# Royal Blue

    repo_root = Path(r"c:\bank+marketing")
    plots_dir = repo_root / "results" / "plots" / "o2_flaml_20260921T072120Z_24f74c59"
    out_path = repo_root / "Review2_Testing_and_Results.pptx"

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
            p.font.size = Pt(13)
            p.font.bold = True
            p.font.color.rgb = ACCENT_BLUE
        return card

    # =========================================================================
    # SLIDE 1: TITLE SLIDE
    # =========================================================================
    s1 = prs.slides.add_slide(blank_layout)
    apply_bg(s1)

    # Title container
    tb1 = s1.shapes.add_textbox(Inches(1.0), Inches(1.8), Inches(11.333), Inches(3.8))
    tf1 = tb1.text_frame
    tf1.word_wrap = True

    p0 = tf1.paragraphs[0]
    p0.text = "CAPSTONE PROJECT REVIEW-2 (CP1)"
    p0.font.size = Pt(14)
    p0.font.bold = True
    p0.font.color.rgb = ACCENT_BLUE
    p0.space_after = Pt(14)

    p1 = tf1.add_paragraph()
    p1.text = "A Budget-Aware Automated Machine Learning Framework with Multi-Fidelity Optimization and Explainable Model Selection"
    p1.font.size = Pt(28)
    p1.font.bold = True
    p1.font.color.rgb = TEXT_MAIN
    p1.space_after = Pt(16)

    p2 = tf1.add_paragraph()
    p2.text = "Testing, Baseline Verification & Empirical Results (O1 & O2 Milestone)"
    p2.font.size = Pt(18)
    p2.font.color.rgb = ACCENT_GREEN
    p2.space_after = Pt(20)

    p3 = tf1.add_paragraph()
    p3.text = "Benchmark: UCI Bank Marketing Dataset (45,211 Instances) | Engine: FLAML Reference Baseline"
    p3.font.size = Pt(13)
    p3.font.color.rgb = TEXT_MUTED

    # =========================================================================
    # SLIDE 2: MAIN SLIDE - TESTING & RESULTS (Exact Requested Content)
    # =========================================================================
    s2 = prs.slides.add_slide(blank_layout)
    apply_bg(s2)

    # Header
    tb_head = s2.shapes.add_textbox(Inches(0.7), Inches(0.4), Inches(11.9), Inches(0.6))
    tf_h = tb_head.text_frame
    p_h = tf_h.paragraphs[0]
    p_h.text = "TESTING & RESULTS"
    p_h.font.size = Pt(24)
    p_h.font.bold = True
    p_h.font.color.rgb = TEXT_MAIN

    p_sub = tf_h.add_paragraph()
    p_sub.text = "Automated Verification Suite, Empirical Benchmark Telemetry & Project Milestone Status"
    p_sub.font.size = Pt(11)
    p_sub.font.color.rgb = TEXT_MUTED

    # Column 1: TESTING PERFORMED (Left: 4.0 in)
    add_card(s2, Inches(0.7), Inches(1.2), Inches(4.3), Inches(5.7), title="TESTING PERFORMED")
    tb_test = s2.shapes.add_textbox(Inches(0.9), Inches(1.75), Inches(3.9), Inches(5.0))
    tf_t = tb_test.text_frame
    tf_t.word_wrap = True
    tf_t.margin_top = tf_t.margin_bottom = tf_t.margin_left = tf_t.margin_right = 0

    tests_items = [
        ("Dataset / Schema Validation", "Verified 45,211 rows, semicolon parsing, schemas, and literal 'unknown' levels preserved (test_data.py)."),
        ("Preprocessing & Leakage Checks", "Strict exclusion of target leakage feature 'duration'; imputers/encoders fit strictly on train partition (test_preprocessing.py)."),
        ("Train/Val/Test Split Verification", "Deterministic stratified 64/16/20 split (28,934 / 7,234 / 9,043) with zero partition overlap (test_split.py)."),
        ("AutoML / Baseline Pipeline", "End-to-end execution of FLAML pipeline under search budget limits with artifact generation (test_baseline.py)."),
        ("Model Evaluation Metrics", "Precision, Recall, F1, ROC-AUC, and 10-bin Expected Calibration Error tested (test_metrics.py)."),
        ("Reproducibility & Stability", "Deterministic seeds validated; pairwise model selection stability across random seeds (test_metrics.py)."),
        ("Runtime & Resource Telemetry", "Process CPU %, peak RAM (RSS), runtime, and honest unsupported energy abstraction (test_telemetry.py)."),
        ("Test Suite Pass Rate", "28 of 28 Unit Tests Passed (100% Pass Rate).")
    ]

    for i, (head, desc) in enumerate(tests_items):
        p = tf_t.paragraphs[0] if i == 0 else tf_t.add_paragraph()
        p.space_after = Pt(6)
        r1 = p.add_run()
        r1.text = f"• {head}: "
        r1.font.size = Pt(9.5)
        r1.font.bold = True
        r1.font.color.rgb = TEXT_MAIN if i < 7 else ACCENT_GREEN

        r2 = p.add_run()
        r2.text = desc
        r2.font.size = Pt(9)
        r2.font.color.rgb = TEXT_MUTED if i < 7 else ACCENT_GREEN

    # Column 2: RESULTS Table (Middle: 4.4 in)
    add_card(s2, Inches(5.2), Inches(1.2), Inches(4.3), Inches(5.7), title="ACTUAL MEASURED RESULTS (60s BUDGET)")

    # Insert Results Table
    rows = [
        ("Best Model", "Random Forest (rf)"),
        ("Accuracy", "0.8934 (89.34%)"),
        ("Precision", "0.6469 (64.69%)"),
        ("Recall", "0.1957 (19.57%)"),
        ("F1-Score", "0.3004"),
        ("Test ROC-AUC", "0.8060"),
        ("Validation ROC-AUC", "0.8058"),
        ("Calibration Error (ECE)", "0.0108"),
        ("Runtime", "60.20 s"),
        ("Explored Trials", "16 configurations"),
        ("CPU Usage (Mean / Peak)", "369.06% / 1106.20%"),
        ("Memory Usage (Peak RSS)", "304.84 MB"),
        ("Energy Consumption", "Not Measured (unsupported)")
    ]

    table_shape = s2.shapes.add_table(len(rows) + 1, 2, Inches(5.35), Inches(1.7), Inches(4.0), Inches(5.0))
    table = table_shape.table
    table.columns[0].width = Inches(2.2)
    table.columns[1].width = Inches(1.8)

    # Header
    cell_00 = table.cell(0, 0)
    cell_01 = table.cell(0, 1)
    cell_00.text = "Metric"
    cell_01.text = "Actual Result"
    for c in [cell_00, cell_01]:
        c.fill.solid()
        c.fill.fore_color.rgb = TABLE_HEADER
        p = c.text_frame.paragraphs[0]
        p.font.size = Pt(9.5)
        p.font.bold = True
        p.font.color.rgb = TEXT_MAIN

    for idx, (m, val) in enumerate(rows, start=1):
        c0 = table.cell(idx, 0)
        c1 = table.cell(idx, 1)
        c0.text = m
        c1.text = val
        for c in [c0, c1]:
            c.fill.solid()
            c.fill.fore_color.rgb = RGBColor(22, 32, 50) if idx % 2 == 0 else CARD_BG
            p = c.text_frame.paragraphs[0]
            p.font.size = Pt(8.5)
            p.font.color.rgb = TEXT_MAIN if c == c0 else ACCENT_BLUE
            if c == c1:
                p.alignment = PP_ALIGN.RIGHT

    # Column 3: Top = Visual Search Curve, Bottom = Current Status (Right: 3.0 in)
    # Visual Image Card
    add_card(s2, Inches(9.7), Inches(1.2), Inches(2.9), Inches(3.0), title="SEARCH TRAJECTORY")
    search_img = plots_dir / "validation_score_vs_search_time.png"
    if search_img.exists():
        s2.shapes.add_picture(str(search_img), Inches(9.8), Inches(1.65), width=Inches(2.7), height=Inches(2.4))

    # Current Status Card
    add_card(s2, Inches(9.7), Inches(4.35), Inches(2.9), Inches(2.55), title="CURRENT STATUS")
    tb_stat = s2.shapes.add_textbox(Inches(9.85), Inches(4.8), Inches(2.6), Inches(2.0))
    tf_s = tb_stat.text_frame
    tf_s.word_wrap = True
    tf_s.margin_top = tf_s.margin_bottom = tf_s.margin_left = tf_s.margin_right = 0

    status_items = [
        ("Baseline Experiment", "Completed", ACCENT_GREEN),
        ("Multi-Fidelity Opt.", "Pending (O3 / CP2)", RGBColor(234, 179, 8)),
        ("Early Stopping", "Pending (O3 / CP2)", RGBColor(234, 179, 8)),
        ("Resource-Aware Selection", "Pending (O4 / CP2)", RGBColor(234, 179, 8)),
        ("Explainable Selection", "Pending (O4 / CP2)", RGBColor(234, 179, 8)),
    ]

    for i, (feat, stat, col) in enumerate(status_items):
        p = tf_s.paragraphs[0] if i == 0 else tf_s.add_paragraph()
        p.space_after = Pt(4)
        r1 = p.add_run()
        r1.text = f"• {feat}: "
        r1.font.size = Pt(8.5)
        r1.font.bold = True
        r1.font.color.rgb = TEXT_MAIN

        r2 = p.add_run()
        r2.text = stat
        r2.font.size = Pt(8.5)
        r2.font.bold = True
        r2.font.color.rgb = col

    # =========================================================================
    # SLIDE 3: VISUAL EMPIRICAL EVIDENCE (PLOTS & DIAGNOSTICS)
    # =========================================================================
    s3 = prs.slides.add_slide(blank_layout)
    apply_bg(s3)

    tb_h3 = s3.shapes.add_textbox(Inches(0.7), Inches(0.4), Inches(11.9), Inches(0.6))
    tf_h3 = tb_h3.text_frame
    p_h3 = tf_h3.paragraphs[0]
    p_h3.text = "EMPIRICAL BASELINE DIAGNOSTICS & TELEMETRY"
    p_h3.font.size = Pt(24)
    p_h3.font.bold = True
    p_h3.font.color.rgb = TEXT_MAIN

    p_sub3 = tf_h3.add_paragraph()
    p_sub3.text = "Generated Diagnostic Artifacts for 60s FLAML Reference Run (Random Forest Selected)"
    p_sub3.font.size = Pt(11)
    p_sub3.font.color.rgb = TEXT_MUTED

    # 3 Plot Cards side by side
    plot_defs = [
        ("Confusion Matrix (Test Partition)", plots_dir / "confusion_matrix.png", Inches(0.7), "TN: 7,872 | FP: 113\nFN: 851  | TP: 207"),
        ("Calibration Curve (Reliability)", plots_dir / "calibration_curve.png", Inches(4.85), "ECE: 0.0108 across 10 uniform probability bins"),
        ("System Resource Telemetry", plots_dir / "resource_usage.png", Inches(9.0), "Peak RAM: 304.84 MB | Mean CPU: 369.06%")
    ]

    for title, path, left, caption in plot_defs:
        add_card(s3, left, Inches(1.2), Inches(3.65), Inches(5.7), title=title)
        if path.exists():
            s3.shapes.add_picture(str(path), left + Inches(0.15), Inches(1.75), width=Inches(3.35), height=Inches(3.9))
        
        tb_cap = s3.shapes.add_textbox(left + Inches(0.2), Inches(5.8), Inches(3.25), Inches(0.9))
        tf_c = tb_cap.text_frame
        tf_c.word_wrap = True
        p_c = tf_c.paragraphs[0]
        p_c.text = caption
        p_c.font.size = Pt(9.5)
        p_c.font.color.rgb = ACCENT_BLUE

    # Save presentation
    prs.save(str(out_path))
    print(f"Presentation generated successfully: {out_path}")

if __name__ == "__main__":
    create_deck()
