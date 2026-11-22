# Deliverable D6: Repository & Reproducibility Package

**Project Title:** A Budget-Aware Automated Machine Learning Framework with Multi-Fidelity Optimization and Explainable Model Selection  
**Project ID:** KLCAP-2026-00160  
**Target Milestone:** Objective 4 (O4) Complete Reproducibility & Deployment Package  

---

## 1. Directory Structure

```
c:\bank+marketing\
├── .venv\                           # Python 3.12 virtual environment
├── bank\                            # Benchmark dataset directory
│   ├── bank-full.csv                # Primary UCI Bank Marketing benchmark (45,211 rows)
│   └── bank-names.txt               # Dataset provenance and attribute documentation
├── configs\                         # Experiment YAML configurations
│   ├── baseline.yaml                # O2 FLAML reference baseline settings
│   └── multifidelity.yaml           # O3 Multi-Fidelity & Pareto search settings
├── docs\                            # Official D1-D7 Deliverables & Review Reports
│   ├── D1_PROJECT_CHARTER_AND_ARCHITECTURE.md
│   ├── D2_REPRODUCIBLE_REFERENCE_BASELINE.md
│   ├── D3_RESEARCH_CONTRIBUTION_SPECIFICATION.md
│   ├── D4_INTEGRATED_PROTOTYPE_GUIDE.md
│   ├── D5_ACCEPTANCE_AND_VERIFICATION_REPORT.md
│   ├── D6_REPRODUCIBILITY_PACKAGE.md
│   └── D7_FINAL_RESEARCH_REPORT_AND_VIVA.md
├── results\                         # Persisted experimental evidence & models
│   ├── acceptance\                  # Formal acceptance report JSON
│   ├── logs\                        # Run-specific execution logs
│   ├── metrics\                     # Comprehensive JSON metric files
│   ├── models\                      # Trained model joblib bundles
│   ├── plots\                       # Generated ROC, Pareto, & diagnostic charts
│   ├── experiments.db               # SQLite persistence database
│   ├── experiments_summary.csv      # Tabular summary of all runs
│   └── experiments_summary.json     # JSON index of all runs
├── scripts\                         # Executable CLI runners
│   ├── run_acceptance.py            # Automated AC-1..4 and NT-1..6 CLI harness
│   ├── run_baseline.py              # O2 reference baseline runner
│   ├── run_dashboard.py             # Web dashboard & REST API server launcher
│   ├── run_multifidelity.py         # O3 multi-fidelity optimization runner
│   ├── predict_customer.py          # Customer scoring CLI & business calculator
│   └── generate_presentation.py     # Slide deck generator (python-pptx)
├── src\                             # Core source modules
│   ├── api\                         # REST API server & static asset dispatcher
│   ├── data\                        # Loader, validator, splitter, preprocessing
│   ├── db\                          # SQLite database persistence layer
│   ├── experiments\                 # Runner orchestrators, telemetry, artifacts
│   ├── metrics\                     # Classification, calibration, regret, slices
│   ├── optimization\                # Successive Halving, Pareto frontier, space
│   └── web\                         # Single-page web dashboard application
├── tests\                           # 129 automated verification tests (100% pass)
├── pytest.ini                       # Pytest configuration
├── README.md                        # Master repository documentation
├── requirements.txt                 # Pinned dependencies
└── Review3_Testing_and_Results.pptx # Widescreen PowerPoint slide deck
```

---

## 2. Environment Setup & Dependency Installation

The framework requires Python 3.11 or 3.12. All dependencies are pinned in `requirements.txt`:

```powershell
# 1. Clone repository and navigate to root
cd c:\bank+marketing

# 2. Create and activate a virtual environment
python -m venv .venv
.\.venv\Scripts\activate

# 3. Install pinned dependencies
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

---

## 3. Core Execution Commands

### 1. Launch the Interactive Web Dashboard & REST API:
```powershell
.\.venv\Scripts\python.exe scripts/run_dashboard.py
```
Access the dashboard at `http://127.0.0.1:8000/`.

### 2. Run the Formal Acceptance & Negative Tests Harness:
```powershell
.\.venv\Scripts\python.exe scripts/run_acceptance.py
```

### 3. Run the Full Automated Test Suite (129 tests):
```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

### 4. Run the Proposed Multi-Fidelity Optimizer:
```powershell
.\.venv\Scripts\python.exe scripts/run_multifidelity.py --budget 60.0 --candidates 12 --seed 42 --strategy knee_point
```

### 5. Run Single Customer Prediction with Explainability:
```powershell
.\.venv\Scripts\python.exe scripts/predict_customer.py --sample
```

### 6. Run Batch CSV Scoring:
```powershell
.\.venv\Scripts\python.exe scripts/predict_customer.py `
    --batch results/batch_test_input.csv `
    --output results/batch_test_output.csv
```

### 7. Regenerate Review PowerPoint Slides:
```powershell
.\.venv\Scripts\python.exe scripts/generate_presentation.py
```
Output: `Review3_Testing_and_Results.pptx`.
