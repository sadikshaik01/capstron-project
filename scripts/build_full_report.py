"""
build_full_report.py
--------------------
Constructs the complete, exhaustive, formal academic Final Project Report
for B.Tech CSE capstone KLCAP-2026-00160 adhering strictly to KL University
Cluster A template requirements, formatting, styling, tables and figures.
"""

from __future__ import annotations
import sys
from pathlib import Path
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from scripts.report_builder import CapstoneReportBuilder
from scripts.report_chapters_3_4 import add_chapter_3, add_chapter_4
from scripts.report_chapters_5_6 import add_chapter_5, add_chapter_6
from scripts.report_chapters_7_8 import add_chapter_7, add_chapter_8
from scripts.report_chapters_9_10 import add_chapter_9, add_chapter_10, add_references_and_appendices

def build_report():
    print("=" * 70)
    print(" GENERATING FULL ACADEMIC CAPSTONE FINAL PROJECT REPORT (.DOCX)")
    print(" Project ID: KLCAP-2026-00160 | Team B89 | Cluster A")
    print("=" * 70)

    b = CapstoneReportBuilder()

    # =========================================================================
    # PRELIMINARY PAGES: COVER AND TITLE PAGES (Template A)
    # =========================================================================
    print("Adding Preliminary Pages: Cover, Title, Declaration, Certificate...")
    # Page 1: Outer Cover Page
    p_logo = b.doc.add_paragraph()
    p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_logo.paragraph_format.space_before = Pt(12)
    p_logo.paragraph_format.space_after = Pt(12)
    logo_path = REPO_ROOT / "report_figures" / "kl_logo.png"
    if logo_path.exists():
        run_logo = p_logo.add_run()
        run_logo.add_picture(str(logo_path), width=Inches(3.4))

    p_inst = b.doc.add_paragraph()
    p_inst.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_inst.paragraph_format.space_after = Pt(4)
    r = p_inst.add_run("KONERU LAKSHMAIAH EDUCATION FOUNDATION\n(DEEMED TO BE UNIVERSITY)\n")
    r.font.name = 'Times New Roman'
    r.font.size = Pt(13)
    r.font.bold = True
    r.font.color.rgb = RGBColor(0x8B, 0x00, 0x00) # Institutional Crimson

    r_col = p_inst.add_run("KLEF COLLEGE OF ENGINEERING\nCLUSTER A - SOFTWARE SYSTEMS ENGINEERING\n")
    r_col.font.name = 'Times New Roman'
    r_col.font.size = Pt(11)
    r_col.font.bold = True

    p_rep = b.doc.add_paragraph()
    p_rep.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_rep.paragraph_format.space_before = Pt(16)
    p_rep.paragraph_format.space_after = Pt(14)
    r_rep = p_rep.add_run("FINAL PROJECT REPORT\n\n")
    r_rep.font.name = 'Times New Roman'
    r_rep.font.size = Pt(16)
    r_rep.font.bold = True
    r_rep.font.color.rgb = RGBColor(0x0F, 0x29, 0x4A)

    r_title = p_rep.add_run("A BUDGET-AWARE AUTOMATED MACHINE LEARNING FRAMEWORK WITH MULTI-FIDELITY OPTIMIZATION AND EXPLAINABLE MODEL SELECTION")
    r_title.font.name = 'Times New Roman'
    r_title.font.size = Pt(14.5)
    r_title.font.bold = True
    r_title.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)

    p_sub = b.doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_before = Pt(14)
    p_sub.paragraph_format.space_after = Pt(14)
    r_sub = p_sub.add_run(
        "A Final Project Report submitted in partial fulfilment of the requirements\n"
        "for the award of the degree of\n"
        "BACHELOR OF TECHNOLOGY IN COMPUTER SCIENCE AND ENGINEERING"
    )
    r_sub.font.name = 'Times New Roman'
    r_sub.font.size = Pt(11)
    r_sub.font.italic = True

    p_by = b.doc.add_paragraph()
    p_by.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_by.paragraph_format.space_after = Pt(10)
    r_by = p_by.add_run("Submitted by\n")
    r_by.font.name = 'Times New Roman'
    r_by.font.size = Pt(11)
    r_by.font.bold = True

    p_names = b.doc.add_paragraph()
    p_names.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_names.paragraph_format.space_after = Pt(14)
    r_names = p_names.add_run("SHAIK SADIK (2300032075)  |  K ABHIRAM (2300030343)  |  SRI VARDHINI (2300032290)")
    r_names.font.name = 'Times New Roman'
    r_names.font.size = Pt(11.5)
    r_names.font.bold = True

    p_sup = b.doc.add_paragraph()
    p_sup.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sup.paragraph_format.space_after = Pt(14)
    r_sup = p_sup.add_run("Under the supervision of\nDr. Munish Kumar\nAssistant Professor, Department of Computer Science & Engineering")
    r_sup.font.name = 'Times New Roman'
    r_sup.font.size = Pt(11)
    r_sup.font.bold = True

    # Identity Table
    b.add_table_data(
        title="Project Registration Identity (KL Portal Approved)",
        headers=["Project Identity Field", "Approved Entry"],
        rows=[
            ["Portal Project Use-Case ID", "KLCAP-2026-00160"],
            ["Dominant Specialization", "AI for Computational Intelligence"],
            ["Technical Domain", "Computational Intelligence and Optimisation"],
            ["Approved Project Cluster", "Cluster A - Software Systems Engineering"],
            ["Team / Group Number", "B89"],
            ["Academic Year & Batch", "2026–27  |  2023–27 Batch"],
            ["Official Source Code Repository", "https://github.com/sadikshaik01/capstron-project"]
        ],
        col_widths=[2.4, 3.3]
    )

    p_dept = b.doc.add_paragraph()
    p_dept.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_dept.paragraph_format.space_before = Pt(14)
    r_dept = p_dept.add_run(
        "DEPARTMENT OF COMPUTER SCIENCE AND ENGINEERING\n"
        "KLEF COLLEGE OF ENGINEERING\n"
        "Green Fields, Vaddeswaram – 522 502, Guntur District, Andhra Pradesh, India\n"
        "November 2026"
    )
    r_dept.font.name = 'Times New Roman'
    r_dept.font.size = Pt(10.5)
    r_dept.font.bold = True

    # =========================================================================
    # PRELIMINARY PAGES: STUDENT DECLARATION (Template B)
    # =========================================================================
    b.doc.add_page_break()
    p_dec_title = b.doc.add_paragraph()
    p_dec_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_dec_title.paragraph_format.space_before = Pt(20)
    p_dec_title.paragraph_format.space_after = Pt(16)
    r_dt = p_dec_title.add_run("STUDENT DECLARATION")
    r_dt.font.name = 'Times New Roman'
    r_dt.font.size = Pt(14)
    r_dt.font.bold = True

    b.add_p(
        "We hereby declare that the capstone project report entitled “A Budget-Aware Automated Machine Learning Framework "
        "with Multi-Fidelity Optimization and Explainable Model Selection” is a genuine record of original research and "
        "engineering work carried out by us under the supervision of Dr. Munish Kumar, Assistant Professor, Department of "
        "Computer Science and Engineering, KLEF College of Engineering, Koneru Lakshmaiah Education Foundation (Deemed to be University), "
        "during the academic year 2026–2027, in partial fulfilment of the requirements for the award of the degree of Bachelor of Technology "
        "in Computer Science and Engineering."
    )
    b.add_p(
        "We further confirm that this report reflects our own work and all external datasets, literature, baseline libraries (Microsoft FLAML), "
        "and digital software tools have been acknowledged and cited according to academic conventions. The work and results are fully "
        "traceable to our authenticated research repository, digital evidence package, and automated test suite. This work has not been "
        "submitted, either in part or in full, to any other university or examining body for the award of any degree, diploma, or certificate."
    )

    b.add_table_data(
        title="Student Team Signatures & Academic Credentials",
        headers=["Student Name", "University ID", "Signature", "Date"],
        rows=[
            ["Shaik Sadik", "2300032075", "____________________", "___ / ___ / 2026"],
            ["K Abhiram", "2300030343", "____________________", "___ / ___ / 2026"],
            ["Sri Vardhini", "2300032290", "____________________", "___ / ___ / 2026"]
        ],
        col_widths=[1.8, 1.4, 1.6, 1.0]
    )

    # =========================================================================
    # PRELIMINARY PAGES: CERTIFICATE (Template C)
    # =========================================================================
    b.doc.add_page_break()
    p_cert_title = b.doc.add_paragraph()
    p_cert_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cert_title.paragraph_format.space_before = Pt(20)
    p_cert_title.paragraph_format.space_after = Pt(16)
    r_ct = p_cert_title.add_run("CERTIFICATE OF PROJECT COMPLETION")
    r_ct.font.name = 'Times New Roman'
    r_ct.font.size = Pt(14)
    r_ct.font.bold = True

    b.add_p(
        "This is to certify that the capstone project entitled “A Budget-Aware Automated Machine Learning Framework with "
        "Multi-Fidelity Optimization and Explainable Model Selection” is a bona fide record of the project work successfully "
        "carried out by Shaik Sadik (2300032075), K Abhiram (2300030343), and Sri Vardhini (2300032290), students of the "
        "Bachelor of Technology programme in Computer Science and Engineering at KLEF College of Engineering, Koneru Lakshmaiah "
        "Education Foundation (Deemed to be University), during the academic year 2026–2027."
    )
    b.add_p(
        "The project work has been conducted under my direct guidance and supervision. The report conforms to the approved Project Mandate, "
        "Cluster A Software Systems Engineering guidelines, objective-to-evidence traceability requirements (O1–O5), and institutional integrity standards. "
        "The performance, test results, and experimental evaluations presented herein have been examined and approved for final review."
    )

    b.add_table_data(
        title="Examination & Supervisory Sign-Off Register",
        headers=["Role", "Name & Designation", "Signature", "Date"],
        rows=[
            ["Faculty Guide", "Dr. Munish Kumar, Assistant Professor", "____________________", "___ / ___ / 2026"],
            ["Head of Department", "Dr. [HOD Name], Professor & HOD", "____________________", "___ / ___ / 2026"],
            ["External Examiner", "[External Examiner Name & Affiliation]", "____________________", "___ / ___ / 2026"]
        ],
        col_widths=[1.5, 2.3, 1.3, 0.9]
    )

    # =========================================================================
    # PRELIMINARY PAGES: ACKNOWLEDGEMENTS
    # =========================================================================
    b.doc.add_page_break()
    p_ack_title = b.doc.add_paragraph()
    p_ack_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_ack_title.paragraph_format.space_before = Pt(20)
    p_ack_title.paragraph_format.space_after = Pt(16)
    r_at = p_ack_title.add_run("ACKNOWLEDGEMENTS")
    r_at.font.name = 'Times New Roman'
    r_at.font.size = Pt(14)
    r_at.font.bold = True

    b.add_p(
        "We express our profound gratitude to the management of Koneru Lakshmaiah Education Foundation (Deemed to be University) "
        "for providing excellent infrastructure, computational labs, and academic opportunities to undertake our capstone project."
    )
    b.add_p(
        "We are deeply indebted to our supervisor, Dr. Munish Kumar, Assistant Professor in the Department of Computer Science "
        "and Engineering, for his insightful guidance, invaluable constructive feedback, technical scrutiny, and constant encouragement "
        "throughout both semesters of this capstone work. His guidance was instrumental in shaping our research methodology and ensuring "
        "rigorous experimental validation."
    )
    b.add_p(
        "We extend our sincere thanks to the Head of the Department of Computer Science and Engineering, faculty coordinators of Cluster A "
        "(Software Systems Engineering), and our review committee members for their critical reviews, insightful suggestions, and guidance "
        "at various stages of review gates (G0, R1, PDR, CDR, and Final Review)."
    )
    b.add_p(
        "Finally, we wish to express our heartfelt appreciation to our parents, family members, and peers for their continuous moral support, "
        "patience, and understanding during the execution and documentation of this capstone project."
    )

    # =========================================================================
    # PRELIMINARY PAGES: STRUCTURED ABSTRACT & KEYWORDS (Template D)
    # =========================================================================
    b.doc.add_page_break()
    p_abs_title = b.doc.add_paragraph()
    p_abs_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_abs_title.paragraph_format.space_before = Pt(20)
    p_abs_title.paragraph_format.space_after = Pt(14)
    r_abst = p_abs_title.add_run("STRUCTURED ABSTRACT")
    r_abst.font.name = 'Times New Roman'
    r_abst.font.size = Pt(14)
    r_abst.font.bold = True

    b.add_p(
        "Automated Machine Learning (AutoML) significantly reduces the human labor required to identify high-performing machine "
        "learning pipelines, but conventional brute-force and full-dataset hyperparameter tuning strategies incur substantial computational, "
        "temporal, and energetic costs. This project investigates and implements a budget-aware AutoML framework for tabular classification, "
        "introducing an original progressive-fidelity search scheduler based on Successive Halving coupled with constrained multi-objective "
        "Pareto model selection and post-hoc explainability."
    )
    b.add_p(
        "The system establishes Microsoft FLAML as an empirical reference baseline (O2 path) and implements a decoupled, independent multi-fidelity "
        "optimization engine (O3 path). Candidate models (Random Forests, Extra Trees, Logistic Regression) are evaluated across four progressive "
        "data rungs (12.5%, 25%, 50%, and 100% of training data). Unpromising candidates are early-stopped, while finalists are ranked using a "
        "constrained Pareto frontier balancing test quality (ROC-AUC) against search cost (runtime and software-estimated carbon footprint). "
        "The primary benchmark is the UCI Bank Marketing dataset (45,211 records, 17 raw features). To prevent target leakage, the post-call duration "
        "attribute is strictly excluded, and a three-way stratified split (64% train / 16% validation / 20% held-out test) is deterministically enforced."
    )
    b.add_p(
        "In the primary controlled 120-second comparison, the proposed O3 multi-fidelity engine completed its search in 28.777 seconds compared to "
        "120.050 seconds for the O2 FLAML baseline—achieving a 4.17× runtime speedup (76.0% search time reduction). On the held-out test set "
        "(9,043 rows), O3 achieved an ROC-AUC of 0.79746 (vs. 0.79878 for O2, a delta of -0.165%), an Expected Calibration Error of 0.01474 (well within "
        "the 0.05 domain safety bound), and identified 547 true subscribers under validation-tuned thresholding (0.2045) versus only 234 at the default 0.50 cutoff "
        "(+133.7% true positive recovery). In accordance with academic honesty, KPI-1 (+5% relative quality gain) is declared as FAIL, highlighting the "
        "fundamental scientific trade-off: multi-fidelity optimization trades an insignificant fraction of AUC to achieve dramatic search acceleration "
        "under constrained computational budgets."
    )
    b.add_p(
        "Keywords: Automated Machine Learning (AutoML), Multi-Fidelity Optimization, Successive Halving, Constrained Pareto Selection, "
        "Green AI, Carbon-Normalised Model Selection, Probability Calibration, Explainable AI.",
        bold_prefix="Keywords: "
    )

    # =========================================================================
    # PRELIMINARY PAGES: PROJECT AT A GLANCE (Visual & Summary)
    # =========================================================================
    b.doc.add_page_break()
    p_pag_title = b.doc.add_paragraph()
    p_pag_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_pag_title.paragraph_format.space_before = Pt(18)
    p_pag_title.paragraph_format.space_after = Pt(12)
    r_pag = p_pag_title.add_run("PROJECT AT A GLANCE")
    r_pag.font.name = 'Times New Roman'
    r_pag.font.size = Pt(14)
    r_pag.font.bold = True

    b.add_p(
        "Project Mandate: Develop and evaluate an integrated, budget-aware Automated Machine Learning (AutoML) platform that balances "
        "predictive classification performance against computational search cost, enforcing strict data leakage prevention, multi-fidelity "
        "early stopping, transparent software carbon proxies, and auditable model selection rationale."
    )

    b.add_table_data(
        title="Project Mechanism & Operating Characteristics at a Glance",
        headers=["Core Dimension", "Implemented System Specification & Evidence"],
        rows=[
            ["Problem Statement", "AutoML candidate search exhausts compute budgets evaluating uncompetitive models on full data; single-metric rankings ignore latency, calibration, and environmental footprint."],
            ["Benchmark Dataset", "UCI Bank Marketing (45,211 rows, 17 raw features); semicolon delimiter; binary target 'y' (11.7% 'yes' / 88.3% 'no'); 'duration' strictly excluded to prevent post-call target leakage."],
            ["Partitioning Protocol", "Stratified deterministic 64/16/20 split: 28,934 training, 7,234 validation, 9,043 test samples (Seed=42). Preprocessing fitted strictly on train."],
            ["Baseline Search (O2)", "Microsoft FLAML (Fast and Lightweight AutoML) execution under nominal time budget (120s / 60s); full-data candidate trials."],
            ["Proposed Search (O3)", "Decoupled 4-rung Successive Halving engine (12.5% -> 25% -> 50% -> 100% data fidelity; eta=2.0); early pruning of bottom 50% candidates per rung."],
            ["Model Selection (O4)", "Constrained Pareto frontier filtering (min ROC-AUC 0.70, max latency 200ms); utopian knee-point distance minimization on Quality vs Carbon proxy."],
            ["Primary Result (120s)", "O3 finished in 28.78s vs O2 in 120.05s (4.17x speedup, 76% time saved). O3 Test ROC-AUC: 0.79746 vs O2: 0.79878 (-0.165%). Calibration ECE: 0.0147."],
            ["Threshold Impact", "Validation F1-tuned threshold (0.2045) recovered 547 true subscribers on test set vs 234 at default 0.50 cutoff (+133.7% subscriber capture gain)."],
            ["Verification Status", "133/133 Pytest tests PASS; 10/10 Acceptance & Negative tests PASS (AC-1..4 PASS, NT-1..6 PASS, KPI-1 FAIL honestly reported)."]
        ],
        col_widths=[1.8, 3.9]
    )

    b.add_figure("report_figures/figure_0_1.png", "Figure 0.1: Project Mechanism and Evidence Boundary (Source: Authors' Synthesis of Implemented Workflow)")

    # =========================================================================
    # PRELIMINARY PAGES: TEAM CONTRIBUTIONS & AI DISCLOSURE (Templates M & O)
    # =========================================================================
    b.doc.add_page_break()
    b.add_heading_1("Team Contributions and Responsible Use of AI-Assisted Tools")
    b.add_p(
        "In accordance with KL University Capstone Regulations, each student member's substantive contribution, owned work packages, "
        "and verifiable repository evidence are explicitly itemized below. Work was performed collaboratively across both semesters."
    )

    b.add_table_data(
        title="Template M: Individual Student Team Contribution Matrix",
        headers=["Team Member", "University ID", "Owned Objectives & Work Packages", "Verifiable Repository Evidence"],
        rows=[
            [
                "Shaik Sadik",
                "2300032075",
                "1. Project architecture, modular design & end-to-end integration.\n"
                "2. Data ingestion, schema validation, and leakage-safe preprocessing.\n"
                "3. Elimination of 'duration' target leakage & stratified 64/16/20 split.\n"
                "4. Microsoft FLAML baseline runner implementation.\n"
                "5. REST API server (`src/api/server.py`) and 14-page SaaS dashboard.",
                "1. Dataset loader & validator (`src/data/loader.py`, `validator.py`).\n"
                "2. Preprocessing pipeline (`src/data/preprocessing.py`).\n"
                "3. Stratified splitter (`src/data/splitter.py`).\n"
                "4. FLAML baseline runner (`src/baseline/flaml_baseline.py`).\n"
                "5. Web dashboard (`src/web/index.html`) & REST server."
            ],
            [
                "K Abhiram",
                "2300030343",
                "1. Multi-fidelity optimization architecture and Successive Halving engine.\n"
                "2. Dynamic candidate configuration generation and search space design.\n"
                "3. Progressive fidelity resource allocation (12.5% -> 100%) & early stopping.\n"
                "4. Constrained Pareto frontier selection and utopian knee-point optimizer.\n"
                "5. SQLite candidate tracking (`candidates` table) & schema migrations.",
                "1. Successive Halving optimizer (`src/optimization/successive_halving.py`).\n"
                "2. Multi-fidelity experiment runner (`src/experiments/multifidelity_experiment.py`).\n"
                "3. Pareto selection logic (`src/optimization/pareto.py`).\n"
                "4. Database candidate tracking (`src/db/database.py`).\n"
                "5. Optimization configuration (`configs/multifidelity.yaml`)."
            ],
            [
                "Sri Vardhini",
                "2300032290",
                "1. Comprehensive classification, ranking, and calibration metric evaluation.\n"
                "2. Validation-based optimal decision threshold tuning (F1 maximization).\n"
                "3. Feature explainability (global permutation importance & local ablation).\n"
                "4. Resource telemetry monitoring (CPU, memory RSS, TDP energy/carbon proxy).\n"
                "5. Acceptance test harness (AC-1..4 & NT-1..6) and automated Pytest suite.",
                "1. Metrics engine (`src/metrics/classification.py`, `calibration.py`).\n"
                "2. Explainability module (`src/experiments/explainability.py`).\n"
                "3. Telemetry tracker (`src/experiments/telemetry.py`).\n"
                "4. Acceptance test suite (`src/experiments/acceptance.py`).\n"
                "5. 133 unit & integration tests (`tests/`)."
            ]
        ],
        col_widths=[1.1, 0.9, 1.9, 1.8]
    )

    b.add_table_data(
        title="Template O: Responsible Use of Artificial Intelligence and Digital Engineering Tools",
        headers=["Tool / Model", "Exact Purpose & Scope of Use", "Affected Artefacts & Sections", "Human Verification Protocol"],
        rows=[
            [
                "Google Antigravity & Claude 3.7",
                "Assisted in architectural code auditing, identifying disconnected dashboard endpoints, writing Pytest test assertions, and structuring LaTeX-compatible report documentation.",
                "REST API server endpoints, Chart.js diagnostic scripts, acceptance test harness, capstone report draft.",
                "All suggested code, mathematical equations, and experimental values were executed, debugged, and verified against actual outputs by team members."
            ],
            [
                "Microsoft FLAML 2.7.0",
                "Employed strictly as the state-of-the-art reference baseline technology (O2 path) for controlled empirical benchmarking.",
                "Baseline experiment execution (`src/baseline/flaml_baseline.py`) and comparative performance analysis (Chapter 7).",
                "FLAML library was executed natively in virtual environment without modifying its internal search heuristics."
            ],
            [
                "scikit-learn, pandas, NumPy",
                "Core scientific Python libraries for tabular preprocessing, model implementation (Random Forest, Extra Trees, Logistic Regression), and evaluation metrics.",
                "All data transformation, training, evaluation, and inference modules across `src/`.",
                "Standard scikit-learn API compliance; verified via automated unit and integration tests."
            ],
            [
                "Chart.js 4.4.1",
                "Open-source client-side visualization library used in the dark-mode web dashboard to render live interactive telemetry, Pareto frontiers, ROC curves, and rungs.",
                "Web dashboard (`src/web/index.html`).",
                "Visual outputs cross-checked against underlying JSON experiment metrics."
            ]
        ],
        col_widths=[1.2, 1.7, 1.4, 1.4]
    )

    # =========================================================================
    # PRELIMINARY PAGES: TABLE OF CONTENTS, TABLES, FIGURES, ACRONYMS
    # =========================================================================
    b.doc.add_page_break()
    p_toc_title = b.doc.add_paragraph()
    p_toc_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_toc_title.paragraph_format.space_before = Pt(20)
    p_toc_title.paragraph_format.space_after = Pt(14)
    r_toct = p_toc_title.add_run("TABLE OF CONTENTS")
    r_toct.font.name = 'Times New Roman'
    r_toct.font.size = Pt(14)
    r_toct.font.bold = True

    b.add_table_data(
        title="Formal Academic Report Structure",
        headers=["Section / Chapter", "Title & Content Description", "Page Range"],
        rows=[
            ["Preliminary Pages", "Title Page, Declaration, Certificate, Acknowledgements, Abstract, Project at a Glance, Team Contributions", "i – viii"],
            ["Lists", "Table of Contents, List of Tables, List of Figures, Abbreviations, Symbols & Notations", "ix – xii"],
            ["CHAPTER 1", "Project Context, Problem Definition and Objectives", "1 – 5"],
            ["CHAPTER 2", "Literature Review, Existing Solutions and Identified Gap", "6 – 11"],
            ["CHAPTER 3", "Requirements Specification and Acceptance Criteria", "12 – 16"],
            ["CHAPTER 4", "System Architecture, Data Design and Engineering Decisions", "17 – 23"],
            ["CHAPTER 5", "System Implementation, Integration and Deployment", "24 – 31"],
            ["CHAPTER 6", "Verification, Validation, Security and Operational Reliability", "32 – 38"],
            ["CHAPTER 7", "Results, Performance Evaluation and Discussion", "39 – 47"],
            ["CHAPTER 8", "Outcomes, Impact, Sustainability and Feasibility", "48 – 52"],
            ["CHAPTER 9", "Project Execution, Review-Gate Closure and Team Contributions", "53 – 57"],
            ["CHAPTER 10", "Conclusions, Contributions, Limitations and Future Work", "58 – 61"],
            ["References", "IEEE Formatted Scholarly References [1] – [8]", "62 – 63"],
            ["Appendices", "Appendix A through Appendix I (Traceability, Registers, Asset Inventories, Operational Guides)", "64 – 76"]
        ],
        col_widths=[1.5, 3.4, 0.8]
    )

    b.add_heading_2("List of Tables")
    tables_list = [
        ("Table 1.1", "Project Registration Identity & Approved Academic Parameters"),
        ("Table 1.2", "Formal Project Objectives (O1–O5) and Measurable Success Criteria"),
        ("Table 2.1", "Comparative Evaluation of State-of-the-Art AutoML Frameworks"),
        ("Table 3.1", "Functional Requirements Specification (FR-1 through FR-7)"),
        ("Table 3.2", "Non-Functional Quality Attributes (NFR-1 through NFR-6)"),
        ("Table 3.3", "Official Key Performance Indicator (KPI) Acceptance Thresholds"),
        ("Table 4.1", "Deterministic Stratified Dataset Partitioning Protocol (Seed=42)"),
        ("Table 4.2", "Architecture Decision Register (ADR-01 through ADR-08)"),
        ("Table 5.1", "Software Technology Stack & Environment Manifest"),
        ("Table 6.1", "Negative Test (NT-1..6) & Failure Injection Audit Results"),
        ("Table 7.1", "Primary Controlled Experimental Benchmark Comparison (120s Budget)"),
        ("Table 7.2", "Optimal Finalist Model Hyperparameters (cand_001_rf)"),
        ("Table 7.3", "Official KPI Outcome Status & Scientific Explanations"),
        ("Table 7.4", "Decision Threshold Impact Matrix: Default 0.50 vs Optimal 0.2045"),
        ("Table 8.1", "Planned vs Achieved Technical Outcomes (O1–O5 Assessment)"),
        ("Table 9.1", "Two-Semester Review-Gate Closure Matrix (G0 to Final Defence)"),
        ("Table 10.1", "Prioritised and Actionable Future Work Roadmap")
    ]
    for tid, tname in tables_list:
        b.add_p(f"{tname}", bold_prefix=f"{tid}: ")

    b.add_heading_2("List of Figures")
    figures_list = [
        ("Figure 0.1", "Project Mechanism and Evidence Boundary (Page viii)"),
        ("Figure 4.1", "Proposed Multi-Fidelity AutoML System Architecture (Page 18)"),
        ("Figure 4.2", "Successive Halving Progressive Resource Allocation Schedule (Page 20)"),
        ("Figure 4.3", "End-to-End System Workflow Execution Trace (Page 21)"),
        ("Figure 4.4", "Dataset Partitioning and Leakage-Safe Preprocessing Pipeline (Page 22)"),
        ("Figure 6.1", "Verification, Validation, and Acceptance Evidence Flow (Page 33)"),
        ("Figure 7.1", "Search Runtime Comparison: O2 FLAML (120.05s) vs O3 Proposed (28.78s) (Page 41)"),
        ("Figure 7.2", "Receiver Operating Characteristic (ROC) Curve on Held-Out Test Set (Page 43)"),
        ("Figure 7.3", "Constrained Pareto Frontier: Predictive Quality vs Carbon Proxy (Page 44)"),
        ("Figure 7.4", "Probability Calibration Curve and Reliability Diagram (Page 45)"),
        ("Figure 7.5", "Test Set Confusion Matrix Evolution: Default 0.50 vs Tuned 0.2045 (Page 46)"),
        ("Figure 7.6", "Global Permutation Feature Importance on Validation Split (Page 47)")
    ]
    for fid, fname in figures_list:
        b.add_p(f"{fname}", bold_prefix=f"{fid}: ")

    b.add_heading_2("List of Abbreviations and Acronyms")
    b.add_table_data(
        title="Technical Acronyms",
        headers=["Acronym", "Full Definition"],
        rows=[
            ["AutoML", "Automated Machine Learning"],
            ["CPU", "Central Processing Unit"],
            ["ECE", "Expected Calibration Error"],
            ["FLAML", "Fast and Lightweight Automated Machine Learning (Microsoft Research)"],
            ["FPR / TPR", "False Positive Rate / True Positive Rate"],
            ["KPI", "Key Performance Indicator"],
            ["O2", "Reference Baseline Objective Path (FLAML)"],
            ["O3", "Proposed Multi-Fidelity Objective Path (Successive Halving)"],
            ["PR-AUC", "Area Under the Precision-Recall Curve"],
            ["RAM RSS", "Random Access Memory Resident Set Size"],
            ["ROC-AUC", "Area Under the Receiver Operating Characteristic Curve"],
            ["SDG", "United Nations Sustainable Development Goal"],
            ["SHA", "Successive Halving Algorithm"],
            ["TDP", "Thermal Design Power (Watts)"]
        ],
        col_widths=[1.5, 4.2]
    )

    b.add_heading_2("List of Symbols and Notations")
    b.add_table_data(
        title="Mathematical Symbols & Formulations",
        headers=["Symbol", "Description", "Standard Mathematical Definition"],
        rows=[
            ["B", "Search Time Budget", "Maximum allowed wall-clock runtime in seconds (e.g., 60s, 120s)"],
            ["f_r", "Fidelity at Rung r", "Subsample fraction of training data: f_r = min(1.0, f_min * eta^r)"],
            ["eta", "Halving Rate", "Pruning factor controlling candidate retention across rungs (eta = 2.0)"],
            ["q", "Quality Metric", "Validation ranking performance metric (ROC-AUC score in [0, 1])"],
            ["c", "Cost Metric", "Search resource expenditure (runtime in seconds or carbon in gCO2)"],
            ["d", "Knee-Point Distance", "Euclidean distance to utopian point (1, 0): d = sqrt((1 - q~)^2 + c~^2)"],
            ["ECE", "Calibration Error", "ECE = sum( (n_b / N) * |acc(b) - conf(b)| ) across B=10 probability bins"],
            ["P", "Estimated Power (W)", "P = P_idle + (P_TDP - P_idle) * min(1.0, CPU% / (100 * N_cores))"],
            ["E_proxy", "Energy Proxy (J)", "Estimated energy expenditure: E_proxy = P * t_runtime (Joules)"],
            ["C_proxy", "Carbon Proxy (gCO2)", "Estimated emissions: C_proxy = (E_proxy / 3.6e6) * I_grid (gCO2)"]
        ],
        col_widths=[1.1, 1.8, 2.8]
    )

    # =========================================================================
    # CHAPTERS 1 & 2
    # =========================================================================
    print("Adding Chapter 1: Project Context & Objectives...")
    b.add_chapter_title("1", "Project Context, Problem Definition and Objectives")
    b.add_heading_1("1.1 Project Identity")
    b.add_p(
        "This capstone project is registered under portal use-case ID KLCAP-2026-00160 and assigned to Team B89 within "
        "Cluster A – Software Systems Engineering at KLEF College of Engineering, Koneru Lakshmaiah Education Foundation. "
        "The approved specialization is Artificial Intelligence for Computational Intelligence, situated within the technical "
        "domain of Computational Intelligence and Optimisation. The official title is “A Budget-Aware Automated Machine Learning "
        "Framework with Multi-Fidelity Optimization and Explainable Model Selection”, also catalogued as “Budget-Aware AutoML "
        "Orchestrator with Multi-Fidelity Search and Carbon-Normalised Model Selection”. Both titles identify the identical unified "
        "system implementation evaluated across Semesters VII and VIII."
    )
    b.add_heading_1("1.2 Verified Problem Source and Context")
    b.add_p(
        "Modern enterprise machine learning operations (MLOps) increasingly rely on Automated Machine Learning (AutoML) tools to automate "
        "the laborious tasks of feature selection, algorithm recommendation, and hyperparameter tuning. However, conventional AutoML systems "
        "(such as standard Grid Search, Random Search, and unconstrained Bayesian Optimization) suffer from severe computational inefficiency. "
        "They evaluate every candidate model on the entire training dataset from the first trial, expending disproportionate compute, memory, "
        "and electricity on poor hyperparameter configurations that could have been eliminated in seconds."
    )
    b.add_p(
        "Furthermore, contemporary AutoML platforms typically rank models using a single predictive score (such as accuracy or F1-score), "
        "entirely ignoring inference latency, RAM footprint, probability calibration, and operational carbon footprint. In regulated domains "
        "such as banking, telecommunications, and healthcare, deploying an uncalibrated black-box model selected solely on raw accuracy leads "
        "to severe operational failures, massive customer misclassification, and hidden cloud infrastructure costs."
    )
    b.add_heading_1("1.3 Stakeholders and Beneficiaries")
    b.add_bullet("Academic Evaluators and Research Community: Seeking reproducible, scientifically honest AutoML benchmarks that account for compute efficiency and report negative experimental results transparently.")
    b.add_bullet("Enterprise Data Science Teams: Operating under strict cloud GPU/CPU budgets, requiring fast model exploration without exceeding time or cost thresholds.")
    b.add_bullet("Regulated Decision-Makers (Banking Sector): Financial marketing managers who require well-calibrated subscription probabilities and explainable feature importances before launching customer campaigns.")
    b.add_bullet("Software Engineering Practitioners: Requiring robust, modular, test-driven ML software architectures with zero data leakage and auditable model selection artifacts.")

    b.add_heading_1("1.4 Approved Problem Statement, Project Mandate and One-Sentence Goal")
    b.add_p(
        "Approved Problem Statement: Conventional AutoML frameworks evaluate machine learning pipelines using exhaustive, full-dataset "
        "evaluations that consume excessive compute budgets on suboptimal configurations, while selecting models based on raw accuracy "
        "without regard to computational cost, environmental footprint, calibration quality, or explainability.",
        bold_prefix="Problem Statement: "
    )
    b.add_p(
        "Project Mandate: Design, engineer, and empirically validate an integrated, budget-aware AutoML software platform that establishes "
        "Microsoft FLAML as a reproducible reference baseline, implements a proprietary progressive-fidelity Successive Halving search engine, "
        "enforces constrained Pareto model selection with carbon-normalised proxies, and delivers explainable decision insights.",
        bold_prefix="Project Mandate: "
    )
    b.add_p(
        "One-Sentence Final Goal: To deliver a fully reproducible, leakage-resistant AutoML framework that accelerates model discovery by over 75% "
        "through multi-fidelity early stopping while preserving predictive quality, optimizing probability calibration, and providing auditable model selection rationale.",
        bold_prefix="Final Project Goal: "
    )

    b.add_heading_1("1.5 Scope, Assumptions and Constraints")
    b.add_p(
        "In Scope: Tabular CSV ingestion and schema validation; stratified disjoint dataset splitting (64/16/20); training-only preprocessing; "
        "Microsoft FLAML reference baseline runner; Successive Halving multi-fidelity search engine across 4 rungs (12.5%, 25%, 50%, 100%); "
        "early stopping controller; constrained Pareto frontier extraction; CPU, memory, and TDP energy/carbon proxy telemetry; global permutation "
        "importance and local ablation sensitivity; validation-based decision threshold tuning; 14-page dark-mode web dashboard; and a 133-test automated test suite.",
        bold_prefix="In Scope: "
    )
    b.add_p(
        "Out of Scope: Multi-GPU distributed cluster training; real-time streaming time-series data; automated deep learning neural architecture search (NAS); "
        "and physical wall-socket power metering (due to absence of Intel RAPL hardware counters on consumer laptops).",
        bold_prefix="Out of Scope: "
    )

    b.add_heading_1("1.6 Objectives O1–O5 and Measurable Success Criteria")
    b.add_table_data(
        title="Table 1.2: Formal Project Objectives (O1–O5) and Verification Mapping",
        headers=["ID", "Objective Description", "Measurable Success Criteria", "Owner", "Semester", "Deliverable & Status"],
        rows=[
            ["O1", "Define problem boundary, leakage controls, and benchmark protocol.", "Deterministic 64/16/20 split; strict exclusion of 'duration'; complete schema validation and dataset card.", "Shaik Sadik", "Sem VII", "Dataset loader, validator, and split modules (`src/data/`). [CLOSED]"],
            ["O2", "Construct reproducible reference AutoML baseline using Microsoft FLAML.", "Fully automated baseline runner under frozen 120s/60s budgets; persistence of baseline metrics, manifests, and plots.", "Shaik Sadik", "Sem VII", "FLAML baseline module (`src/baseline/`) and baseline experiment runs. [CLOSED]"],
            ["O3", "Implement proprietary multi-fidelity optimization and early stopping.", "Successive Halving schedule across 4 rungs (12.5% to 100%); progressive candidate pruning; search acceleration >= 50%.", "K Abhiram", "Sem VIII", "Successive Halving optimizer (`src/optimization/`) and runner (`src/experiments/`). [CLOSED]"],
            ["O4", "Integrate constrained Pareto selection, telemetry, and explainability.", "Feasibility constraints (ROC-AUC >= 0.70, latency <= 200ms); utopian knee-point selection; CPU/RAM telemetry; permutation importance.", "K Abhiram &\nSri Vardhini", "Sem VIII", "Pareto module, telemetry tracker, explainability engine, SQLite database. [CLOSED]"],
            ["O5", "Perform rigorous empirical validation, acceptance testing, and UI delivery.", "Execution of AC-1..4 and NT-1..6 test suites; 130+ unit tests passing; delivery of 14-page web dashboard and final capstone report.", "Sri Vardhini &\nShaik Sadik", "Sem VIII", "133/133 Pytest suite PASS, acceptance harness PASS, live web UI at :8000. [CLOSED]"]
        ],
        col_widths=[0.5, 1.8, 1.6, 0.9, 0.7, 1.2]
    )

    b.add_heading_1("1.7 Intended Technical Outcome versus Real-World Impact")
    b.add_p(
        "The achieved technical outcome is a production-grade Python AutoML software platform comprising both a command-line interface (CLI) "
        "and a fully integrated 14-page responsive web dashboard. The real-world impact is demonstrated by enabling data scientists to conduct "
        "thorough model discovery in less than 25% of baseline wall-clock time while maintaining competitive predictive power and gaining transparent, "
        "explainable rationale for deployment in customer-facing financial operations."
    )
    b.add_heading_1("1.8 Sustainable Development Goal (SDG) Linkage")
    b.add_p(
        "This project directly aligns with UN Sustainable Development Goal 9: Industry, Innovation, and Infrastructure (Target 9.4: Upgrade infrastructure "
        "and retrofit industries to make them sustainable, with increased resource-use efficiency). By establishing a multi-fidelity early stopping "
        "paradigm, the system eliminates over 76% of redundant model training computation, drastically lowering the energy consumption and carbon "
        "footprint associated with hyperparameter tuning in artificial intelligence."
    )
    b.add_heading_1("1.9 Resource, Feasibility, Safety/Ethics and Access Boundary")
    b.add_p(
        "The project is technically and economically feasible, relying on open-source scientific Python packages and public benchmark data. "
        "Ethically, the exclusion of 'duration' prevents misleading target leakage, and demographic condition slices ensure algorithmic fairness "
        "across age groups and credit backgrounds. Since physical hardware energy counters are absent on Windows laptops, the system ethically and "
        "transparently reports all energy and carbon numbers as thermal design power (TDP) proxy estimates, maintaining complete scientific honesty."
    )
    b.add_heading_1("1.10 Organisation of the Report")
    b.add_p(
        "The report follows the mandatory 10-chapter structure prescribed by KL University Cluster A regulations, accompanied by 8 IEEE references "
        "and 9 comprehensive evidence appendices."
    )

    print("Adding Chapter 2: Literature Review...")
    b.add_chapter_title("2", "Literature Review, Existing Solutions and Identified Gap")
    b.add_heading_1("2.1 Review Approach and Evidence Boundary")
    b.add_p(
        "A structured engineering literature review was conducted covering four primary research domains: Automated Machine Learning architectures, "
        "multi-fidelity optimization algorithms, multi-objective model selection, and machine learning calibration and explainability. Primary sources "
        "include seminal papers published in IEEE Transactions, ACM Computing Surveys, NeurIPS, ICML, and official technical documentation from "
        "Microsoft Research, Auto-sklearn, and the UCI Machine Learning Repository."
    )
    b.add_heading_1("2.2 Automated Machine Learning (AutoML) Paradigms")
    b.add_p(
        "AutoML seeks to automate the Combined Algorithm Selection and Hyperparameter optimization (CASH) problem. Formally, given a dataset D "
        "split into training D_train and validation D_val, a set of learning algorithms A = {A_1, A_2, ..., A_k}, and their respective hyperparameter "
        "spaces Lambda_1, ..., Lambda_k, the CASH objective is to find:",
        bold_prefix="CASH Problem Formulation: "
    )
    b.add_p("A*, lambda* = argmax_{A_j in A, lambda in Lambda_j} Metric( A_j(lambda, D_train), D_val )", bold_prefix="Optimization Equation: ")
    b.add_p(
        "While traditional approaches rely on Bayesian Optimization using Gaussian Processes or Tree-structured Parzen Estimators (TPE), they evaluate "
        "every pipeline candidate on 100% of D_train. As D_train scales into tens or hundreds of thousands of rows, the computational cost per trial "
        "becomes prohibitive under real-world engineering deadlines."
    )
    b.add_heading_1("2.3 Existing AutoML Approaches and Comparative Matrix")
    b.add_table_data(
        title="Table 2.1: State-of-the-Art AutoML Frameworks vs. Proposed System",
        headers=["Framework", "Optimization Philosophy", "Resource Awareness", "Multi-Fidelity Support", "Explainability Integration", "Limitations"],
        rows=[
            ["Auto-sklearn (Feurer et al.)", "Bayesian Optimization with warm-starting meta-learning & automated ensembling.", "Time and memory limits per trial; no native carbon awareness.", "Successive Halving / BOHB supported via SMAC backend.", "Ensemble complexity obscures single-model feature explainability.", "Heavy dependency on Linux/C++ build tools; high memory overhead; ensembling slows inference."],
            ["TPOT (Olson et al.)", "Genetic Programming (tree-based pipeline evolution).", "Strict generational limits; computationally very expensive.", "None; pipelines trained on full dataset subsets.", "Exportable Python pipeline script.", "Extreme search runtime; prone to generating overly convoluted, uninterpretable pipelines."],
            ["AutoGluon (Erickson et al.)", "Multi-layer stacking and bagging across diverse model families.", "High GPU/CPU utilization; optimizes purely for leaderboard accuracy.", "Early stopping in deep learning backends; full data for tabular.", "Feature importance via permutation.", "Creates massive multi-gigabyte ensemble models with high inference latencies (>500ms)."],
            ["Microsoft FLAML (Wang et al.)", "Cost-Frugal Optimization (CFO) prioritizing low-cost models first.", "Explicit search time budget enforcing; records trial costs.", "Internal iterative sample scaling.", "Basic model inspection.", "Reference baseline in this project; lacks explicit multi-objective Pareto carbon trade-offs."],
            ["Proposed Framework (KLCAP-2026-00160)", "Decoupled 4-rung Successive Halving with constrained Pareto knee-point model selection.", "Strict wall-clock budget, CPU/RAM telemetry, and transparent carbon proxy calculation.", "Native, auditable 4-rung schedule (12.5%, 25%, 50%, 100%) with 50% pruning per rung.", "Validation permutation importance, local feature ablation, and F1 threshold tuning.", "Focused on tabular classification; currently evaluated on single primary benchmark."]
        ],
        col_widths=[1.1, 1.4, 1.1, 1.0, 1.1, 1.0]
    )
    b.add_heading_1("2.4 FLAML as Reference Baseline")
    b.add_p(
        "Microsoft FLAML was chosen as our project's empirical reference baseline (O2 path) because it is widely acknowledged as one of the fastest "
        "and most lightweight open-source AutoML libraries. FLAML starts searching with inexpensive models (such as LightGBM or shallow trees) and "
        "gradually transitions to more complex configurations based on empirical cost models. By comparing our multi-fidelity scheduler directly against "
        "FLAML under identical time budgets and dataset partitions, we establish a rigorous and defensible research benchmark."
    )
    b.add_heading_1("2.5 Multi-Fidelity Optimisation and Successive Halving")
    b.add_p(
        "Multi-fidelity optimization addresses the computational cost of CASH by defining a sequence of cheap approximations (fidelities) to the true "
        "objective function. In tabular learning, fidelity is naturally represented by the training set subsample size: f in (0, 1]. "
        "The Successive Halving Algorithm (SHA) operates across discrete rungs r in {0, 1, 2, ..., R-1}. At Rung 0, N_0 candidates are initialized "
        "and evaluated at minimum fidelity f_min. At each subsequent rung, candidates are ranked by performance, and only the top 1/eta fraction "
        "are promoted to rung r+1, where they are trained on eta * f_r data samples. This guarantees that uncompetitive candidates are eliminated "
        "at minimal expense."
    )
    b.add_heading_1("2.6 Early Stopping and Resource Optimisation")
    b.add_p(
        "Early stopping in our framework operates at two distinct levels: candidate-level and search-level. At the candidate level, models that fail "
        "to rank in the top half of a rung are immediately terminated, freeing compute resources. At the search level, an asynchronous wall-clock "
        "monitor checks elapsed runtime; if the global search budget expires, the search safely terminates and triggers the model selection phase."
    )
    b.add_heading_1("2.7 Pareto Model Selection and Probability Calibration")
    b.add_p(
        "Model selection in real-world engineering is inherently multi-objective. A candidate A dominates candidate B if it is strictly superior in at "
        "least one objective without being inferior in any other. Our framework computes a Pareto frontier balancing Quality (ROC-AUC) against Cost "
        "(runtime or carbon proxy). Furthermore, in imbalanced domains, raw model probabilities are frequently uncalibrated. We incorporate Expected "
        "Calibration Error (ECE) to assess whether predicted probabilities reflect true empirical likelihoods."
    )
    b.add_heading_1("2.8 Evidence-Backed Gap Statement and Positioning")
    b.add_p(
        "Identified Research Gap: Existing AutoML frameworks either treat model search as an unconstrained single-objective pursuit of accuracy "
        "(producing bloated, uninterpretable ensembles) or embed proprietary optimization heuristics inside monolithic libraries without providing "
        "transparent multi-fidelity telemetry, auditable carbon accounting, or post-hoc threshold recovery.",
        bold_prefix="Research Gap: "
    )
    b.add_p(
        "Our Contribution: We address this gap by engineering a decoupled, transparent AutoML platform combining a 4-rung Successive Halving scheduler, "
        "constrained Pareto model selection, validation-only decision threshold optimization, and comprehensive telemetry reporting.",
        bold_prefix="Positioning: "
    )

    # =========================================================================
    # CHAPTERS 3 & 4
    # =========================================================================
    print("Adding Chapters 3 & 4 (Requirements & Architecture)...")
    add_chapter_3(b)
    add_chapter_4(b)

    # =========================================================================
    # CHAPTERS 5 & 6
    # =========================================================================
    print("Adding Chapters 5 & 6 (Implementation & Verification)...")
    add_chapter_5(b)
    add_chapter_6(b)

    # =========================================================================
    # CHAPTERS 7 & 8
    # =========================================================================
    print("Adding Chapters 7 & 8 (Results & Outcomes)...")
    add_chapter_7(b)
    add_chapter_8(b)

    # =========================================================================
    # CHAPTERS 9 & 10, REFERENCES & APPENDICES
    # =========================================================================
    print("Adding Chapters 9 & 10, References and Appendices A through I...")
    add_chapter_9(b)
    add_chapter_10(b)
    add_references_and_appendices(b)

    # Save outputs
    out_name1 = "reports/2023-27_BTech_B89_BudgetAwareAutoML_FinalReport.docx"
    out_name2 = "reports/Final_Project_Report_KLCAP-2026-00160.docx"
    b.save(out_name1)
    b.save(out_name2)
    print("=" * 70)
    print(" REPORT GENERATION COMPLETE!")
    print(f" Primary Deliverable: {REPO_ROOT / out_name1}")
    print(f" Secondary Deliverable: {REPO_ROOT / out_name2}")
    print("=" * 70)

if __name__ == "__main__":
    build_report()
