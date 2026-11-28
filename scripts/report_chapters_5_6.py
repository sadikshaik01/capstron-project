"""
report_chapters_5_6.py
----------------------
Generates Chapters 5 and 6 of the Capstone Final Report:
- Chapter 5: System Implementation, Integration and Deployment
- Chapter 6: Verification, Validation, Security and Operational Reliability
"""

from docx.shared import Inches, Pt, RGBColor
from scripts.report_builder import CapstoneReportBuilder

def add_chapter_5(b: CapstoneReportBuilder):
    b.add_chapter_title("5", "System Implementation, Integration and Deployment")

    b.add_heading_1("5.1 Repository Structure, Branching and Module Map")
    b.add_p(
        "The software repository is organized following clean software architecture principles, separating core domain logic, "
        "data ingestion pipelines, optimization algorithms, API services, web frontend assets, and test fixtures into distinct packages. "
        "The repository tree is structured as follows:",
        bold_prefix="Repository Layout: "
    )
    b.add_bullet("`configs/`: Central YAML configuration files (`baseline.yaml`, `multifidelity.yaml`, `experiments.yaml`) declaring search spaces, rungs, and seeds.")
    b.add_bullet("`data/`: Benchmark datasets (`bank/bank-full.csv`, `processed/`) with SHA-256 fingerprint verification.")
    b.add_bullet("`src/data/`: Data ingestion (`loader.py`), schema validation (`validator.py`), stratified splitting (`splitter.py`), and train-only preprocessing (`preprocessing.py`).")
    b.add_bullet("`src/baseline/`: Microsoft FLAML reference baseline runner (`flaml_baseline.py`).")
    b.add_bullet("`src/optimization/`: Successive Halving controller (`successive_halving.py`) and constrained Pareto selector (`pareto.py`).")
    b.add_bullet("`src/experiments/`: End-to-end experiment orchestration (`multifidelity_experiment.py`), telemetry tracking (`telemetry.py`), explainability (`explainability.py`), and acceptance harness (`acceptance.py`).")
    b.add_bullet("`src/metrics/`: Precision, recall, ROC-AUC, PR-AUC (`classification.py`), Expected Calibration Error (`calibration.py`), and demographic fairness slices (`slices.py`).")
    b.add_bullet("`src/api/` & `src/web/`: REST API dispatcher (`server.py`) and 14-page responsive dark-mode SaaS dashboard (`index.html`).")
    b.add_bullet("`src/db/`: SQLite database client (`database.py`) tracking experiment metadata and 24-candidate rung execution logs.")
    b.add_bullet("`tests/`: 11 test modules comprising 133 automated unit, integration, and negative failure injection tests.")
    b.add_bullet("`scripts/`: CLI operational runners for experiments, customer prediction, report generation, and database sync.")
    b.add_bullet("`docs/`: 20 comprehensive student and viva documentation guides (`01_Project_Overview.md` to `19_Complete_Project_Workflow.md`).")
    b.add_bullet("`report_figures/`: High-resolution PNG and SVG figures for formal academic reports.")

    b.add_heading_1("5.2 Development Environment and Tools")
    b.add_table_data(
        title="Table 5.1: Software Technology Stack & Environment Manifest",
        headers=["Component / Layer", "Technology / Library", "Version", "Exact Role in Framework"],
        rows=[
            ["Programming Language", "Python (64-bit)", "3.12.14", "Core programming runtime for backend, algorithms, and test execution."],
            ["Baseline AutoML Engine", "Microsoft FLAML", "2.7.0", "Provides state-of-the-art reference baseline search (O2 path)."],
            ["Machine Learning Core", "scikit-learn", "1.7.2", "Implements estimators (RF, ExtraTrees, LogReg), preprocessing, and metrics."],
            ["Data Manipulation", "pandas & NumPy", "2.3.3 / 2.5.3", "High-performance tabular manipulation, array slicing, and matrix transforms."],
            ["Hardware Telemetry", "psutil", "7.2.2", "Measures process CPU utilisation, core counts, and resident RAM memory (RSS)."],
            ["Serialization & Cache", "joblib", "1.6.0", "Serializes trained model bundles, preprocessors, and evaluation manifests."],
            ["Configuration Engine", "PyYAML", "6.0.3", "Parses declarative YAML experiment configurations and hyperparameter grids."],
            ["Testing Framework", "pytest", "8.4.2", "Executes 133 automated unit, integration, boundary, and negative test cases."],
            ["Visualization Engine", "matplotlib & Chart.js", "3.11.2 / 4.4.1", "Generates high-res static diagnostic plots and dynamic web charts."],
            ["Database Engine", "SQLite3 (Standard Lib)", "3.45.0+", "Embedded transactional database tracking experiments and candidate rungs."],
            ["Version Control", "Git & GitHub", "2.47.0+", "Distributed version control: https://github.com/sadikshaik01/capstron-project"]
        ],
        col_widths=[1.3, 1.4, 0.9, 2.1]
    )

    b.add_heading_1("5.3 Dataset Preparation and Leakage-Safe Processing Pipeline")
    b.add_p(
        "Dataset loading is implemented in `src/data/loader.py` with strict delimiter handling (semicolon delimited). "
        "Upon loading, `src/data/validator.py` checks schema conformity against 17 expected columns, verifies that missing value representations "
        "('unknown') are appropriately flagged, and computes a cryptographic SHA-256 fingerprint (d1513ec63b385506f7cfce9f2c5caa9fe99e7ba4e8c3fa264b3aaf0f849ed32d). "
        "The stratified splitter in `src/data/splitter.py` allocates exactly 28,934 training rows, 7,234 validation rows, and 9,043 test rows (Seed=42). "
        "Preprocessing in `src/data/preprocessing.py` drops 'duration', applies median imputation and standard scaling to numeric attributes, "
        "and one-hot encodes categorical attributes using `handle_unknown='ignore'`. Preprocessing is fitted exclusively on training data."
    )

    b.add_heading_1("5.4 FLAML Baseline Implementation (O2 Runner)")
    b.add_p(
        "The reference baseline is encapsulated in `src/baseline/flaml_baseline.py`. It accepts the preprocessed training and validation matrices "
        "and configures FLAML's `AutoML()` class with `time_budget=120.0` (or 60.0), `metric='roc_auc'`, `task='classification'`, and `seed=42`. "
        "FLAML explores diverse estimators (LightGBM, XGBoost, Random Forest, Logistic Regression) using its Cost-Frugal Optimization heuristic. "
        "Upon completion, the best model is evaluated on the validation and held-out test splits, generating `results/metrics/o2_flaml_*_metrics.json` "
        "and an immutable run manifest."
    )

    b.add_heading_1("5.5 Budget-Aware Multi-Fidelity Optimisation Implementation (O3 Runner)")
    b.add_p(
        "The proposed multi-fidelity search engine is implemented in `src/experiments/multifidelity_experiment.py` and driven by `SuccessiveHalver` "
        "in `src/optimization/successive_halving.py`. The candidate generator instantiates 12 diverse configurations across Random Forest "
        "(n_estimators in [50, 100], max_depth in [8, 13, None], min_samples_split in [2, 10]), Extra Trees, and Logistic Regression with L1/L2 penalties. "
        "The scheduler iterates through Rung 0 (12.5% data, 3,616 samples), Rung 1 (25.0% data, 7,233 samples), Rung 2 (50.0% data, 14,467 samples), "
        "and Rung 3 (100% data, 28,934 samples). At each rung, candidates are trained and evaluated on the validation set, with progress reported "
        "via live callbacks to the database and dashboard."
    )

    b.add_heading_1("5.6 Early Stopping and Candidate Pruning Controller")
    b.add_p(
        "Candidate pruning is governed by the promotion condition: at the conclusion of rung r, candidates are sorted descending by validation ROC-AUC. "
        "The top `n_{r+1} = max(floor(n_r / 2.0), min(min_finalists, n_r))` candidates advance; all remaining candidates are marked as 'PRUNED' "
        "and immediately halted. In the production run `ad02e245` with `min_finalists=3`, 6 candidates were pruned at Rung 0, 3 at Rung 1, and 0 at Rung 2, "
        "delivering 3 full-fidelity finalists for Pareto selection after exactly 24 evaluations."
    )

    b.add_heading_1("5.7 Model Selection, Threshold Tuning and Explainability Implementation")
    b.add_p(
        "Constrained Pareto Selection (`src/optimization/pareto.py`) filters finalists against hard constraints: validation ROC-AUC >= 0.70 and "
        "inference latency <= 200 ms. For all non-dominated candidates, normalized quality (ROC-AUC) and normalized cost (carbon proxy in gCO2) "
        "are computed. The candidate minimizing distance to (Quality=1.0, Cost=0.0) is selected. In `ad02e245`, `cand_001_rf` (Random Forest, "
        "n_estimators=100, max_depth=13, min_samples_split=10) strictly dominated on both axes and was selected."
    )
    b.add_p(
        "Decision Threshold Tuning (`src/metrics/classification.py`): In imbalanced binary classification (11.7% positive), the default 0.50 cutoff "
        "is notoriously suboptimal. We execute a 100-point threshold sweep across t in [0.01, 0.99] strictly on validation probabilities to find "
        "the threshold maximizing F1-score: t* = argmax_t F1(y_val, p_val >= t). In run `ad02e245`, t* was determined to be 0.2045. "
        "This threshold is frozen inside the model bundle (`optimal_decision_threshold`) and utilized during test evaluation and live inference."
    )
    b.add_p(
        "Explainability (`src/experiments/explainability.py`): Global permutation importance evaluates the top predictive features on validation data: "
        "poutcome (previous campaign outcome), month, age, contact, and balance. Local ablation calculates instance-level delta probabilities "
        "when each customer feature is modified."
    )

    b.add_heading_1("5.8 Resource Telemetry and Carbon-Normalised Estimation")
    b.add_p(
        "Telemetry tracking (`src/experiments/telemetry.py`) samples process CPU percentage and RAM resident set size (RSS) via `psutil`. "
        "Since physical RAPL counters are unavailable on Windows, the system transparently reports `is_measured=False` and applies a standardized "
        "Thermal Design Power (TDP) proxy model: P_idle = 15.0 W, P_tdp = 65.0 W, core fraction u = min(1.0, CPU% / (100 * N_cores)). "
        "Estimated power P = P_idle + (P_tdp - P_idle) * u. Proxy Energy (Joules) E = P * runtime. Carbon proxy (gCO2) C = (E / 3.6e6) * I_grid, "
        "using regional grid emission intensity I_grid = 475.0 gCO2/kWh. In `ad02e245`, candidate `cand_001_rf` expended 182.73 J (0.02411 gCO2)."
    )

    b.add_heading_1("5.9 Integrated Release, 14-Page Web Dashboard and CLI Operations")
    b.add_p(
        "The platform provides dual interfaces:",
        bold_prefix="Dual Interface Architecture: "
    )
    b.add_bullet("Modular Python CLI (`scripts/predict_customer.py`, `run_experiments.py`, `run_acceptance.py`): Facilitates automated headless execution, batch customer scoring from CSV, and CI/CD test automation.")
    b.add_bullet("14-Page Responsive SaaS Web Dashboard (`src/web/index.html`): Built with modern dark-mode CSS variables (`#090e1a` base, `#111827` surface, `#6366f1` indigo accents) and Chart.js 4.4.1. The dashboard connects to `src/api/server.py` serving 11 live REST endpoints:")
    b.add_p(
        "Dashboard Navigation Tabs: 1. Overview (KPI summary & speedup); 2. Dataset Information (schema & partitions); 3. System Configuration (YAML editor); "
        "4. Run Experiment (live dispatch); 5. Live Telemetry Monitoring (real-time CPU/RAM polling); 6. Multi-Fidelity Rungs (animated ladder & pruning); "
        "7. Model Comparison (O2 vs O3 metrics); 8. Pareto Analysis (interactive 2D frontier); 9. Explainability & Diagnostics (ROC, PR, calibration curves); "
        "10. Energy & Carbon Analytics (TDP proxy charts); 11. Customer Prediction Demo (interactive inference form); 12. Final Results & Evaluation (AC/NT/KPI tables); "
        "13. Testing & Verification Guide; 14. Student Capstone Project Guide."
    )

    b.add_heading_1("5.10 Installation and Execution Guide")
    b.add_p(
        "To set up and run the framework locally in a clean Python virtual environment:",
        bold_prefix="Local Execution Instructions: "
    )
    b.add_bullet("1. Clone repository: `git clone https://github.com/sadikshaik01/capstron-project.git && cd capstron-project`")
    b.add_bullet("2. Create & activate venv: `python -m venv .venv && .\\.venv\\Scripts\\activate` (Windows)")
    b.add_bullet("3. Install dependencies: `python -m pip install --upgrade pip && python -m pip install -r requirements.txt`")
    b.add_bullet("4. Run full test suite: `python -m pytest -v` (133 tests PASS)")
    b.add_bullet("5. Launch acceptance harness: `python scripts/run_acceptance.py` (AC-1..4 PASS, NT-1..6 PASS)")
    b.add_bullet("6. Launch web dashboard server: `python scripts/run_dashboard.py` -> Open `http://127.0.0.1:8000/` in browser.")
    b.add_bullet("7. Run interactive customer prediction: `python scripts/predict_customer.py --sample`")

    b.add_heading_1("5.11 Deployment Status and Production Boundaries")
    b.add_p(
        "The tracked release is an operational research prototype. It is verified as a standalone local server and CLI. It does not include "
        "cloud Kubernetes orchestration, Docker Swarm clustering, or external auth gateways (OAuth2/SSO). It is designed for enterprise data science "
        "experimentation and academic verification."
    )

def add_chapter_6(b: CapstoneReportBuilder):
    b.add_chapter_title("6", "Verification, Validation, Security and Operational Reliability")

    b.add_heading_1("6.1 Verification Strategy and Evidence Flow")
    b.add_p(
        "The verification strategy enforces multi-tier quality assurance covering data integrity, unit correctness, module integration, "
        "experiment reproducibility, negative failure recovery, and acceptance criteria verification. Figure 6.1 illustrates the complete "
        "verification and acceptance evidence flow."
    )
    b.add_figure("report_figures/figure_6_1.png", "Figure 6.1: Verification, Validation, and Acceptance Evidence Flow (Source: Authors' Synthesis)")

    b.add_heading_1("6.2 Unit and Component Testing across 11 Test Modules")
    b.add_p(
        "The test suite is structured into 11 dedicated Pytest modules located in `tests/`:",
        bold_prefix="Test Suite Structure: "
    )
    b.add_bullet("`test_data.py`: Verifies CSV delimiter handling, schema checks, missing value flags, and dataset integrity fingerprints.")
    b.add_bullet("`test_split.py`: Asserts exact 64/16/20 row allocations (28,934 / 7,234 / 9,043) and confirms zero index intersection across splits.")
    b.add_bullet("`test_preprocessing.py`: Validates median/most-frequent imputation, standard scaling, one-hot encoding, and 'duration' exclusion.")
    b.add_bullet("`test_baseline.py`: Verifies Microsoft FLAML runner instantiation, budget enforcement, and baseline metric persistence.")
    b.add_bullet("`test_multifidelity.py`: Tests Successive Halving ladder progression, candidate promotion, and early stopping pruning logic.")
    b.add_bullet("`test_metrics.py`: Verifies mathematical correctness of ROC-AUC, PR-AUC, F1-score, and Expected Calibration Error (ECE).")
    b.add_bullet("`test_slices.py`: Asserts condition-wise demographic slicing across age groups and loan statuses.")
    b.add_bullet("`test_telemetry.py`: Tests CPU sampling, memory RSS recording, hardware unsupported flag, and TDP proxy equations.")
    b.add_bullet("`test_database.py`: Validates SQLite tables (`experiments`, `candidates`), schema migrations, and sync functions.")
    b.add_bullet("`test_api.py`: Tests all 11 REST endpoints, including `/api/predict` valid inference and HTTP 400 rejection.")
    b.add_bullet("`test_acceptance_and_negative.py`: Executes the complete AC-1..4 and NT-1..6 acceptance harness.")

    b.add_heading_1("6.3 Test Suite Reconciliation and Clean Rerun (133 Tests PASS)")
    b.add_p(
        "A complete, clean rerun of the automated test suite was executed in the production Python 3.12.14 virtual environment. "
        "The test runner executed 133 distinct automated test cases across all 11 modules without a single failure or warning:",
        bold_prefix="Test Execution Result: "
    )
    b.add_p(
        "Command: `python -m pytest -q` -> Outcome: `133 passed in 91.87s (0:01:31)`. "
        "This confirms that all backend enhancements, REST API routes, candidate database recording functions, and fairness validation checks "
        "are fully integrated and robust."
    )

    b.add_heading_1("6.4 Data Leakage Controls and Validation Protocols")
    b.add_p(
        "Data leakage prevention is audited via four strict software controls:",
        bold_prefix="Leakage Prevention Controls: "
    )
    b.add_bullet("Feature-Level Leakage Prevention: 'duration' is purged at the earliest data loading phase (`DEFAULT_EXCLUDED_FEATURES = ('duration',)`).")
    b.add_bullet("Split-Level Leakage Prevention: Deterministic stratification (Seed=42) produces mutually disjoint index sets: Set(Train) intersect Set(Val) intersect Set(Test) = Empty Set.")
    b.add_bullet("Transformation-Level Leakage Prevention: The ColumnTransformer executes `fit_transform` solely on the 28,934 training rows; validation and test splits receive `transform` only.")
    b.add_bullet("Evaluation-Level Leakage Prevention: The held-out test split (9,043 rows) is touched exactly once at the end of the experiment to evaluate the frozen finalist model. Search rungs, Pareto selection, and threshold tuning have zero access to test labels.")

    b.add_heading_1("6.5 Performance, Resource and Telemetry Validation")
    b.add_p(
        "Telemetry sampling was validated under high-CPU stress tests. In run `ad02e245`, process CPU utilization peaked at 93.46% (across multiple threads), "
        "RAM RSS peaked at 258.5 MB, and single-customer inference latency averaged 46.04 ms on CPU. Direct hardware energy gracefully reported "
        "`hardware_unsupported`, triggering transparent fallback to TDP proxy calculation."
    )

    b.add_heading_1("6.6 Failure Handling and Negative Test Suite (NT-1 through NT-6)")
    b.add_p(
        "The negative test harness (`scripts/run_acceptance.py`) executed all six mandatory failure scenarios to verify system resilience:"
    )

    b.add_table_data(
        title="Table 6.1: Negative Test (NT-1..6) and Failure Injection Audit Results",
        headers=["Test ID", "Failure Injection Scenario", "Expected Safe System Behaviour", "Actual Observed Result", "Audit Status"],
        rows=[
            ["NT-1", "Multi-Fidelity Contribution: Evaluate candidate progression under constrained budget.", "Verify candidate pruning between rungs; ensure unpromising models do not reach full fidelity.", "12 candidates initialized at Rung 0; 6 pruned at Rung 0; 3 pruned at Rung 1; exactly 3 finalists.", "PASS"],
            ["NT-2", "Interface State & Error Recovery: Inject corrupted CSV data, missing columns, and malformed strings.", "System must trap `ValueError` / `SchemaError`, report informative error message, and safely abort without crash.", "Caught missing columns and illegal characters; returned structured error payload.", "PASS"],
            ["NT-3", "Out-of-Scope Input Rejection: Submit customer record with missing mandatory demographic fields to `/api/predict`.", "API must reject request with HTTP 400 Bad Request and list specific missing fields.", "HTTP 400 returned with validation error: 'Missing required fields: balance, day...'", "PASS"],
            ["NT-4", "Implementation Independence: Execute Successive Halving engine completely decoupled from FLAML.", "Multi-fidelity search and Pareto selection must run without importing FLAML modules.", "Successive Halving executed independently; zero FLAML dependency in O3 pipeline.", "PASS"],
            ["NT-5", "Unequal Comparison Budget Detection: Submit benchmark comparison with mismatched seeds, budgets, or splits.", "Acceptance validator must reject unfair comparison across 7 dimensions (dataset, split, seed, budget, etc.).", "`validate_comparison_fairness()` rejected mismatched budget (60s vs 120s) and seed.", "PASS"],
            ["NT-6", "Uncertainty & Cost Accounting: Assess unmeasured hardware energy on unsupported laptop architecture.", "System must flag `hardware_unsupported`, set direct energy to null, and label proxy estimates transparently.", "`is_measured=False`; TDP proxy calculation executed with explicit proxy labels.", "PASS"]
        ],
        col_widths=[0.6, 1.4, 1.5, 1.7, 0.6]
    )

    b.add_heading_1("6.7 Security Controls, Data Governance and Dependency Auditing")
    b.add_p(
        "Security and data governance controls enforce: (1) Local execution boundary: no telemetry or customer data is transmitted to external cloud endpoints; "
        "(2) Input sanitization: all customer inference fields are type-checked and range-bounded (e.g., age in [18, 120]); (3) Dependency vulnerability auditing: "
        "all packages are pinned to secure versions free from known CVE vulnerabilities; (4) Cryptographic fingerprinting: datasets and models are hashed with SHA-256."
    )

    b.add_heading_1("6.8 Operational Reliability, Error Handling and Abstention Rules")
    b.add_p(
        "The system enforces strict boundary abstention rules (AC-2). In an injected boundary test where all candidates failed the hard quality constraint "
        "(min ROC-AUC set to an unachievable 0.95), the Pareto selector safely returned `selected_candidate = None` and logged a detailed abstention "
        "audit trail. Similarly, if a small budget expires before any candidate completes Rung 3 (100% fidelity), the engine raises a clean `RuntimeError` "
        "rather than deploying an unverified, half-trained model."
    )

    b.add_heading_1("6.9 Verification Conclusion and Acceptance Status")
    b.add_p(
        "All four functional acceptance criteria (AC-1 through AC-4) and all six negative test scenarios (NT-1 through NT-6) achieved 100% PASS status. "
        "The full audit log is cryptographically serialized to `results/acceptance/acceptance_report.json`, verifying that the software platform "
        "is functionally robust, secure, and ready for academic defence."
    )

