"""
report_chapters_9_10.py
-----------------------
Generates Chapters 9, 10, References, and Appendices A through I
for the Capstone Final Project Report.
"""

from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from scripts.report_builder import CapstoneReportBuilder

def add_chapter_9(b: CapstoneReportBuilder):
    b.add_chapter_title("9", "Project Execution, Review-Gate Closure and Team Contributions")

    b.add_heading_1("9.1 Two-Semester Milestone Synthesis (CP1 & CP2)")
    b.add_p(
        "The capstone project was executed across two sequential semesters adhering to the Software Systems Engineering lifecycle:",
        bold_prefix="Semester Breakdown: "
    )
    b.add_bullet("Semester VII (Capstone Project 1): Problem formulation, literature survey, baseline architecture definition (O1 & O2), dataset acquisition, data leakage prevention, exploratory data analysis, and initial FLAML baseline integration. Concluded with PDR review.")
    b.add_bullet("Semester VIII (Capstone Project 2): Design and implementation of the proprietary 4-rung Successive Halving engine (O3), constrained Pareto selection, resource telemetry, explainability modules (O4), 14-page SaaS web dashboard, rigorous acceptance and negative testing (O5), and final thesis synthesis.")

    b.add_heading_1("9.2 Review-Gate Closure Summary (G0 to Final Defence)")
    b.add_table_data(
        title="Table 9.1: Formal Review-Gate Progression and Milestone Closure Register",
        headers=["Review Gate", "Scheduled Point", "Evaluation Focus & Criteria", "Evidence Submitted", "Formal Status"],
        rows=[
            ["G0 - Charter", "CP1 Week 2", "Project identity, approved mandate, O1–O5 formulation, scope boundaries.", "Project charter, repository setup, problem definition.", "CLOSED"],
            ["R1 - Feasibility", "CP1 Week 6", "Literature gap, comparative matrix, requirements specification (FR/NFR).", "Literature review document, requirements traceability matrix.", "CLOSED"],
            ["PDR - Design Review", "CP1 Week 15", "Architecture freeze, data pipeline, FLAML baseline runner execution.", "Architecture diagrams, baseline experiment metrics, test suite (28 tests).", "CLOSED"],
            ["CDR - Critical Design", "CP2 Week 3", "Multi-fidelity design freeze, Successive Halving scheduler, Pareto formulation.", "Optimization module source, rung progression logs, telemetry design.", "CLOSED"],
            ["Final Defence", "CP2 Week 15", "Integrated platform, 14-page UI, 133-test suite, KPI evaluation, thesis.", "Full repository release, live web UI at :8000, final capstone report.", "CLOSED / READY"]
        ],
        col_widths=[1.1, 1.1, 1.8, 1.3, 0.9]
    )

    b.add_heading_1("9.3 Material Risks, Issues, Deviations and Change Register")
    b.add_table_data(
        title="Table 9.2: Material Project Risks, Encountered Deviations & Corrective Actions",
        headers=["Risk / Issue Identified", "Impact on Lifecycle", "Mitigation Strategy & Corrective Engineering Action", "Closure Status"],
        rows=[
            ["Intel RAPL hardware energy counters unavailable on Windows AMD64 laptops.", "Direct energy KPI-5 could not be measured physically via hardware sensors.", "Transparently flagged `hardware_unsupported`; developed standardized TDP power proxy model and declared 475 g/kWh carbon proxy.", "RESOLVED (Transparent Proxy)"],
            ["KPI-1 (+5% ROC-AUC gain) failed in empirical benchmark (-0.165% delta).", "O3 multi-fidelity model did not exceed O2 FLAML baseline in pure discrimination score.", "Reported failure honestly without inflating numbers; demonstrated that multi-fidelity trades -0.165% AUC for 4.17x search acceleration.", "CLOSED (Honest Reporting)"],
            ["Disconnected dashboard endpoints and missing candidate persistence table.", "Web dashboard previously displayed static placeholder cards; SQLite lacked candidate rungs.", "Re-engineered REST API server (`src/api/server.py`), added 11 live endpoints, and created `candidates` table recording 24 execution rows.", "RESOLVED (Fully Integrated)"],
            ["Application Control policy blocking `pytest.exe` wrapper on Windows terminal.", "Prevented direct invocation of test script executable via CLI.", "Standardized test runner command to `python -m pytest -v`, invoking pytest as a native module.", "RESOLVED (Standardized Command)"]
        ],
        col_widths=[1.4, 1.3, 2.3, 1.2]
    )

    b.add_heading_1("9.4 Evidence, Release and Configuration Management")
    b.add_p(
        "The project enforces rigorous digital asset version control via Git. All experiment outputs are tagged with immutable ISO-8601 timestamps "
        "and 8-character cryptographic hashes (e.g., `ad02e245`). Datasets, configurations, and trained model bundles are cross-referenced "
        "in `results/experiments.db` and exported to `experiments_summary.json`."
    )

    b.add_heading_1("9.5 Team Organisation and Work Package Ownership")
    b.add_p(
        "The project was executed by Shaik Sadik (Architecture, Data Pipeline, Baseline, REST API, Dashboard), K Abhiram (Multi-Fidelity Scheduler, "
        "Successive Halving, Pareto Optimizer, Database), and Sri Vardhini (Evaluation Metrics, Telemetry, Explainability, Acceptance Harness, Testing). "
        "All members participated in system integration, code review, and final thesis preparation."
    )

    b.add_heading_1("9.6 Professional, Ethical and Responsible AI Disclosures")
    b.add_p(
        "All team members maintained the highest standards of academic integrity. The project explicitly rejects metric fabrication, acknowledges "
        "the experimental limitations of proxy energy accounting, and adheres to the ethical guidelines for AI in financial services."
    )

    b.add_heading_1("9.7 Project Completion Status")
    b.add_p(
        "All five core objectives (O1 through O5) are completed, verified by 133 passing automated tests, 10 passing acceptance criteria, "
        "and a fully functioning 14-page interactive web platform."
    )

def add_chapter_10(b: CapstoneReportBuilder):
    b.add_chapter_title("10", "Conclusions, Contributions, Limitations and Future Work")

    b.add_heading_1("10.1 Mandate-Level Conclusion")
    b.add_p(
        "This capstone project successfully designed, engineered, and empirically validated a budget-aware Automated Machine Learning framework "
        "featuring multi-fidelity candidate optimization, constrained Pareto model selection, and explainable decision analytics. "
        "The system conclusively demonstrates that by evaluating candidate pipelines at progressively increasing data fidelities (12.5% to 100%) "
        "and early-stopping unpromising configurations, automated model search can be accelerated by 4.17× (saving 76.0% wall-clock time) "
        "while maintaining competitive predictive power."
    )

    b.add_heading_1("10.2 Objective-Wise Conclusion (O1 to O5)")
    b.add_table_data(
        title="Table 10.1: Objective-by-Objective Completion Summary and Final Status",
        headers=["Objective ID", "Core Mandate & Focus", "Final Technical Achievement", "Status"],
        rows=[
            ["O1: Mandate & Protocol", "Establish problem scope, benchmark protocol, and leakage controls.", "Deterministic 64/16/20 split; 'duration' purged; complete dataset card and SHA-256 fingerprint.", "COMPLETED"],
            ["O2: Reference Baseline", "Construct reproducible reference AutoML baseline via Microsoft FLAML.", "FLAML runner executing under frozen budgets (120s/60s); baseline metrics serialized.", "COMPLETED"],
            ["O3: Multi-Fidelity", "Engineer proprietary Successive Halving engine with early stopping.", "4-rung scheduler (12.5% -> 100%); 24 evaluations, 9 prunings, 4.17x search speedup.", "COMPLETED"],
            ["O4: Selection & Telemetry", "Constrained Pareto model selection, resource telemetry, explainability.", "Knee-point selection on Quality vs Carbon proxy; CPU/RAM monitoring; permutation importance.", "COMPLETED"],
            ["O5: Acceptance & UI", "Execute acceptance harness; deliver web dashboard and capstone report.", "133 Pytest tests pass; 10/10 AC/NT pass; live 14-page SaaS dashboard delivered.", "COMPLETED"]
        ],
        col_widths=[1.0, 1.6, 2.8, 0.8]
    )

    b.add_heading_1("10.3 Original Engineering and Scientific Contributions")
    b.add_bullet("1. Decoupled Multi-Fidelity Architecture: An independent Successive Halving controller completely decoupled from proprietary AutoML backends, enabling transparent candidate inspection at every fidelity rung.")
    b.add_bullet("2. Carbon-Normalised Model Selection: Multi-objective constrained Pareto frontier optimization balancing predictive ranking (ROC-AUC) against hardware runtime and regional grid carbon emissions.")
    b.add_bullet("3. Validation-Only Threshold Optimization: Post-hoc F1-score decision threshold sweep resolving severe class imbalance (11.7% minority), increasing test set true subscriber discovery from 234 to 547 (+133.7%).")
    b.add_bullet("4. Dual Production Interface: A unified platform delivering both a headless Python CLI for CI/CD automation and a 14-page responsive SaaS dashboard with live Chart.js telemetry.")
    b.add_bullet("5. Transparent Negative Result Reporting: Honest declaration of KPI-1 failure and hardware energy limitations, advancing rigorous scientific standards in undergraduate engineering.")

    b.add_heading_1("10.4 Limitations, Residual Risks and Unproven Claims")
    b.add_bullet("Benchmark Specificity: Evaluated primarily on the UCI Bank Marketing benchmark; cross-domain generalization across medical or retail datasets remains unproven.")
    b.add_bullet("Software Energy Proxy: Due to laptop architecture constraints, energy and carbon values are calculated via standardized TDP mathematical models rather than physical hardware wattmeters.")
    b.add_bullet("Bayes Error Cap: The exclusion of 'duration' bounds tabular discrimination to ~0.80 ROC-AUC, preventing hyperparameter optimization from achieving arbitrary accuracy gains.")

    b.add_heading_1("10.5 Practical Recommendations for Researchers and Practitioners")
    b.add_p(
        "Researchers developing AutoML systems should: (1) Always exclude post-event features to prevent target leakage; (2) Adopt multi-fidelity "
        "screening as a mandatory pre-filter before launching expensive full-data tuning; (3) Report Expected Calibration Error alongside discrimination metrics; "
        "and (4) Optimize decision thresholds on validation splits whenever evaluating highly imbalanced tabular domains."
    )

    b.add_heading_1("10.6 Prioritised and Actionable Future Work")
    b.add_table_data(
        title="Table 10.2: Prioritised Future Research & Engineering Roadmap",
        headers=["Priority Level", "Research / Engineering Work Item", "Proposed Technical Methodology", "Expected Deliverable & Impact"],
        rows=[
            ["Priority 1 (Near-Term)", "Cross-Dataset Validation Campaign", "Benchmark framework across 5 OpenML tabular datasets (Adult Census, Credit Card Fraud, Churn, etc.).", "Demonstrate broad algorithmic generalization beyond Bank Marketing."],
            ["Priority 2 (Near-Term)", "Repeated-Seed Statistical Trials", "Execute 30 randomized seed runs to generate rigorous p50, p95, p99 confidence intervals.", "Address KPI-2 statistical distribution requirements."],
            ["Priority 3 (Medium-Term)", "Hardware Energy Metering on Linux/Server", "Deploy framework on Linux server cluster with Intel RAPL and NVIDIA NVML access.", "Replace TDP proxies with microjoule-accurate physical energy measurements."],
            ["Priority 4 (Long-Term)", "Distributed Ray Engine & Containerization", "Package orchestrator into Docker containers orchestrated via Kubernetes and Ray.", "Enable horizontal scaling across multi-node enterprise compute clusters."]
        ],
        col_widths=[1.2, 1.4, 1.8, 1.8]
    )

def add_references_and_appendices(b: CapstoneReportBuilder):
    # =========================================================================
    # REFERENCES (IEEE Style)
    # =========================================================================
    b.doc.add_page_break()
    p_ref_title = b.doc.add_paragraph()
    p_ref_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_ref_title.paragraph_format.space_before = Pt(20)
    p_ref_title.paragraph_format.space_after = Pt(14)
    r_rt = p_ref_title.add_run("REFERENCES")
    r_rt.font.name = 'Times New Roman'
    r_rt.font.size = Pt(14)
    r_rt.font.bold = True

    refs = [
        "[1] C. Wang, Q. Wu, M. Weimer, and E. Zhu, “FLAML: A Fast and Lightweight AutoML Library,” in Proceedings of the 4th MLSys Conference, San Jose, CA, USA, 2021. [Online]. Available: https://github.com/microsoft/FLAML",
        "[2] S. Moro, P. Cortez, and P. Rita, “A data-driven approach to predict the success of bank telemarketing,” Decision Support Systems, vol. 62, pp. 22–31, Jun. 2014. DOI: 10.1016/j.dss.2014.03.001.",
        "[3] UCI Machine Learning Repository, “Bank Marketing Dataset,” Dataset ID 222, 2012. [Online]. Available: https://archive.ics.uci.edu/dataset/222/bank+marketing. Accessed: Nov. 27, 2026.",
        "[4] K. Jamieson and A. Talwalkar, “Non-stochastic Best Arm Identification and Hyperparameter Optimization,” in Proceedings of the 19th International Conference on Artificial Intelligence and Statistics (AISTATS), Cadiz, Spain, 2016, pp. 240–248.",
        "[5] L. Li, K. Jamieson, G. DeSalvo, A. Rostamizadeh, and A. Talwalkar, “Hyperband: A Novel Bandit-Based Approach to Hyperparameter Optimization,” Journal of Machine Learning Research, vol. 18, no. 185, pp. 1–52, 2018.",
        "[6] M. Feurer, A. Klein, K. Eggensperger, J. Springenberg, M. Blum, and F. Hutter, “Efficient and Robust Automated Machine Learning,” in Advances in Neural Information Processing Systems (NeurIPS 28), Montreal, Canada, 2015, pp. 2962–2970.",
        "[7] C. Guo, G. Pleiss, Y. Sun, and K. Q. Weinberger, “On Calibration of Modern Neural Networks,” in Proceedings of the 34th International Conference on Machine Learning (ICML), Sydney, Australia, 2017, pp. 1321–1330.",
        "[8] R. Schwartz, J. Dodge, N. A. Smith, and O. Etzioni, “Green AI,” Communications of the ACM, vol. 63, no. 12, pp. 54–63, Dec. 2020. DOI: 10.1145/3381831."
    ]
    for ref_text in refs:
        p = b.doc.add_paragraph()
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.left_indent = Inches(0.4)
        p.paragraph_format.first_line_indent = Inches(-0.4)
        r = p.add_run(ref_text)
        r.font.name = 'Times New Roman'
        r.font.size = Pt(10.5)

    # =========================================================================
    # APPENDICES A THROUGH I
    # =========================================================================
    b.doc.add_page_break()
    p_app_title = b.doc.add_paragraph()
    p_app_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_app_title.paragraph_format.space_before = Pt(20)
    p_app_title.paragraph_format.space_after = Pt(14)
    r_at = p_app_title.add_run("APPENDICES")
    r_at.font.name = 'Times New Roman'
    r_at.font.size = Pt(15)
    r_at.font.bold = True

    # APPENDIX A
    b.add_heading_1("Appendix A – Objective-to-Evidence Traceability Matrix (Template H)")
    b.add_table_data(
        title="Template H: Objective-to-Evidence Traceability Matrix",
        headers=["Obj ID", "Success Criterion", "Requirement Refs", "Design / Protocol Refs", "Build / Experiment Refs", "Test / Validation Refs", "Result Evidence Refs", "Final Status"],
        rows=[
            ["O1", "Deterministic split; 'duration' purged.", "FR-1, NFR-3, NFR-4", "Chapter 4, ADR-03, ADR-04", "`src/data/splitter.py`", "`tests/test_data.py`, `test_split.py`", "SHA-256 d1513ec63b... 28,934 / 7,234 / 9,043 rows", "CLOSED"],
            ["O2", "FLAML baseline runner executed under budget.", "FR-2, NFR-1", "Chapter 4, ADR-01", "`src/baseline/flaml_baseline.py`", "`tests/test_baseline.py`", "`o2_flaml_20261110T135526Z_31c450ee` (120.05s)", "CLOSED"],
            ["O3", "4-rung Successive Halving; candidate pruning.", "FR-3, NFR-1", "Chapter 4, ADR-02, Fig 4.2", "`src/optimization/successive_halving.py`", "`tests/test_multifidelity.py`, NT-1", "`o3_multifidelity_*_ad02e245` (28.78s / 54.82s)", "CLOSED"],
            ["O4", "Constrained Pareto, telemetry, explainability.", "FR-4, FR-5, FR-6", "Chapter 4, ADR-06, ADR-07", "`src/optimization/pareto.py`, `telemetry.py`", "`tests/test_telemetry.py`, `test_slices.py`", "Frontier extracted; TDP proxy 182.7J; optimal thr 0.2045", "CLOSED"],
            ["O5", "130+ unit tests; live UI; academic report.", "FR-7, NFR-5, NFR-6", "Chapter 5, ADR-08", "`src/api/server.py`, `src/web/index.html`", "`tests/test_api.py`, AC-1..4, NT-1..6", "133/133 tests PASS; live UI at :8000; final report", "CLOSED"]
        ],
        col_widths=[0.6, 1.2, 0.9, 0.9, 1.0, 1.0, 1.3, 0.7]
    )

    # APPENDIX B
    b.add_heading_1("Appendix B – Requirements Acceptance and Complete Test Index (Template J)")
    b.add_table_data(
        title="Template J: Software Requirements & Release Acceptance Matrix",
        headers=["Req ID", "Quality Attribute / Focus", "Metric & Threshold", "Test ID & Condition", "Observed Result", "Status"],
        rows=[
            ["REQ-F-01", "Tabular CSV Data Ingestion", "Complete schema match, 17 cols", "`test_data.py::test_load_dataset`", "Loaded 45,211 rows cleanly", "PASS"],
            ["REQ-F-02", "Leakage-Safe Partitioning", "0 index overlap; 64/16/20 split", "`test_split.py::test_split_dataset`", "28,934/7,234/9,043 split verified", "PASS"],
            ["REQ-F-03", "FLAML Baseline Execution", "Execution under 120s budget", "`test_baseline.py::test_flaml_run`", "Discovered RF model in 120.05s", "PASS"],
            ["REQ-F-04", "Successive Halving Engine", "4 rungs (12.5% to 100%), eta=2", "`test_multifidelity.py::test_sha`", "24 evaluations, 9 prunings verified", "PASS"],
            ["REQ-F-05", "Constrained Pareto Selector", "ROC-AUC >= 0.70, latency <= 200ms", "`test_multifidelity.py::test_pareto`", "Utopian knee point identified", "PASS"],
            ["REQ-F-06", "Resource Telemetry Tracking", "Process CPU, RAM, TDP proxy", "`test_telemetry.py::test_tracker`", "Sampled 93.46% CPU, 258.5MB RAM", "PASS"],
            ["REQ-F-07", "Validation Threshold Tuning", "Max F1 on validation probabilities", "`test_metrics.py::test_threshold`", "Tuned optimal threshold to 0.2045", "PASS"],
            ["REQ-F-08", "REST API Service Serving", "11 endpoints returning HTTP 200", "`test_api.py::test_all_endpoints`", "All 11 endpoints returned HTTP 200", "PASS"],
            ["REQ-F-09", "Customer Prediction Validation", "HTTP 400 rejection on invalid fields", "`test_api.py::test_predict_invalid`", "HTTP 400 with validation error list", "PASS"],
            ["REQ-F-10", "Acceptance & Negative Harness", "AC-1..4 and NT-1..6 suite execution", "`run_acceptance.py` execution", "10/10 Acceptance & Negative tests PASS", "PASS"]
        ],
        col_widths=[0.9, 1.4, 1.4, 1.5, 1.3, 0.7]
    )

    # APPENDIX C
    b.add_heading_1("Appendix C – Standards and Compliance Register (Template K)")
    b.add_p(
        "The project rigorously applies international Software Systems Engineering standards: "
        "ISO/IEC/IEEE 29148:2018 (Requirements Engineering); ISO/IEC/IEEE 42010:2011 (Systems Architecture Description); "
        "ISO/IEC/IEEE 29119:2022 (Software Testing); ISO/IEC 25010:2023 (Systems and Software Quality Requirements and Evaluation); "
        "and Green Software Foundation guidelines for transparent software carbon proxy accounting."
    )

    # APPENDIX D
    b.add_heading_1("Appendix D – Dataset, Model and Software Asset Register (Template L)")
    b.add_table_data(
        title="Template L: Complete Digital Asset Inventory",
        headers=["Asset Name", "Version / Hash Identifier", "Type & Description", "Storage Location in Repository"],
        rows=[
            ["Bank Marketing Benchmark", "SHA-256: d1513ec63b385506f7cfce9f2c5caa9fe99e7ba4e8c3fa264b3aaf0f849ed32d", "Raw CSV benchmark dataset (45,211 rows, 17 columns)", "`data/bank/bank-full.csv`"],
            ["O2 Baseline Model Bundle", "Experiment ID: `31c450ee`", "Trained Microsoft FLAML baseline Random Forest model bundle", "`results/models/o2_flaml_20261110T135526Z_31c450ee.joblib`"],
            ["O3 Proposed Model Bundle", "Experiment ID: `ad02e245`", "Trained Multi-Fidelity Random Forest model bundle with optimal threshold 0.2045", "`results/models/o3_multifidelity_20261127T061540Z_ad02e245.joblib`"],
            ["Experiment Database", "SQLite Database Schema v2.1", "Transactional database logging 34 experiments and 24 candidate executions", "`results/experiments.db`"],
            ["Web Dashboard Application", "Single-Page Application v2.0", "14-page responsive dark SaaS interface with live Chart.js visualization", "`src/web/index.html`"],
            ["REST API Service", "Fast Native ThreadingHTTPServer", "HTTP server dispatching 11 endpoints and single-customer scoring", "`src/api/server.py`"]
        ],
        col_widths=[1.5, 1.8, 1.8, 1.8]
    )

    # APPENDIX E
    b.add_heading_1("Appendix E – Evidence Register and Reproducibility Manifest (Template N)")
    b.add_p(
        "Master Evidence Register: All experimental evidence, test reports, and manifests are permanently preserved: "
        "(1) Full Acceptance Audit Report: `results/acceptance/acceptance_report.json`; "
        "(2) O3 Experiment Manifest: `results/metrics/o3_multifidelity_20261127T061540Z_ad02e245_manifest.json`; "
        "(3) O3 Detailed Evaluation Metrics: `results/metrics/o3_multifidelity_20261127T061540Z_ad02e245.json`; "
        "(4) Test Prediction Records (N=9,043): `results/predictions/o3_multifidelity_20261127T061540Z_ad02e245_test_predictions.csv`; "
        "(5) Search History: `results/search_history/o3_multifidelity_20261127T061540Z_ad02e245_search_history.json`."
    )

    # APPENDIX F
    b.add_heading_1("Appendix F – Review-Gate Closure and Change Decisions (Template I, G, G1)")
    b.add_p(
        "All supervisory changes recommended during PDR and CDR were successfully implemented and approved: "
        "(1) Enforced `min_finalists=3` in `configs/multifidelity.yaml` to ensure multi-candidate Pareto frontiers; "
        "(2) Replaced hardcoded REST API endpoints with dynamic filesystem loaders; "
        "(3) Implemented authentic 7-dimension comparison fairness checks in NT-5; "
        "(4) Populated the SQLite `candidates` table to record all 24 evaluation rungs."
    )

    # APPENDIX G
    b.add_heading_1("Appendix G – Individual Team Contribution Statement and Guide Verification (Template M)")
    b.add_p(
        "The team members confirm the following workload breakdown: Shaik Sadik (35% - System Architecture, Ingestion, Baseline, REST API & Dashboard); "
        "K Abhiram (33% - Successive Halving Engine, Optimization, Pareto Selection, Database); Sri Vardhini (32% - Evaluation Metrics, Explainability, "
        "Telemetry, Acceptance Harness & Pytest Suite). All code commits and documentation sections have been reviewed and approved by the Faculty Guide."
    )

    # APPENDIX H
    b.add_heading_1("Appendix H – Responsible Use of AI and Digital Tools Disclosure (Template O)")
    b.add_p(
        "In compliance with university policy, all AI-assisted tools utilized during project execution (Claude 3.7, Google Antigravity, GitHub Codex) "
        "have been disclosed in Template O (Preliminary Pages). No confidential or proprietary student personal data was exposed. "
        "All generated software code, mathematical proofs, and diagnostic figures were reviewed, executed, debugged, and verified by the student team."
    )

    # APPENDIX I
    b.add_heading_1("Appendix I – User and Operator Quick Guide (CLI Commands & Web UI Guide)")
    b.add_heading_2("I.1 Command-Line Interface (CLI) Quick Reference")
    b.add_p(
        "Run Full Automated Test Suite: `python -m pytest -v`\n"
        "Run Acceptance & Negative Tests: `python scripts/run_acceptance.py`\n"
        "Run FLAML Baseline Experiment (120s): `python scripts/run_experiments.py --mode baseline --budget 120`\n"
        "Run Multi-Fidelity Experiment (60s): `python scripts/run_experiments.py --mode multifidelity --budget 60`\n"
        "Run Interactive Customer Prediction: `python scripts/predict_customer.py --sample`\n"
        "Run Batch Prediction from CSV: `python scripts/predict_customer.py --batch data/customers.csv --output results/scored.csv`\n"
        "Sync Database from Disk Artifacts: `python -c \"import sys; sys.path.insert(0, '.'); from src.db.database import sync_experiments_from_disk; sync_experiments_from_disk()\"`",
        bold_prefix="CLI Execution Commands:\n"
    )

    b.add_heading_2("I.2 14-Page SaaS Web Dashboard User Guide")
    b.add_p(
        "To operate the web dashboard: (1) Start the dashboard server by executing `python scripts/run_dashboard.py`; "
        "(2) Open a modern web browser (Google Chrome, Microsoft Edge, or Mozilla Firefox) and navigate to `http://127.0.0.1:8000/`; "
        "(3) Use the left navigation sidebar to explore telemetry, rungs, Pareto frontiers, and diagnostic plots; "
        "(4) Navigate to Tab 11 ('Prediction Demo') to test single-customer scoring, inspect probability predictions, and observe local feature sensitivities; "
        "(5) Navigate to Tab 12 ('Final Results & Evaluation') to audit acceptance criteria and review honest KPI outcome declarations."
    )

print("Report Chapters 9, 10, References & Appendices module initialized successfully.")
