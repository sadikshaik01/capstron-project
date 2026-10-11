# Operating Guide & CLI Reference

This guide provides instructions for operating the framework, running baseline experiments, executing the multi-fidelity optimizer, and reproducing test verification.

## 1. Environment Setup

The repository uses Python 3.12 within a virtual environment.
To invoke Python tools on Windows safely (avoiding AppLocker restrictions on executable wrappers), always use the Python module invocation:

```powershell
# Verify Python version
.\.venv\Scripts\python.exe --version

# Verify dependencies
.\.venv\Scripts\python.exe -m pip list
```

---

## 2. Running Automated Tests

Run the full verification suite (36 tests):

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

To run a specific test suite:

```powershell
# Test multi-fidelity optimizer and Pareto selection
.\.venv\Scripts\python.exe -m pytest tests/test_multifidelity.py -v

# Test data loader and leakage checks
.\.venv\Scripts\python.exe -m pytest tests/test_data.py tests/test_preprocessing.py -v
```

---

## 3. Running the O2 FLAML Reference Baseline

Execute the reference baseline with configurable search budgets:

```powershell
# Run with 60-second budget
.\.venv\Scripts\python.exe scripts/run_baseline.py --budget 60

# Run with 120-second budget
.\.venv\Scripts\python.exe scripts/run_baseline.py --budget 120

# Run with 300-second budget
.\.venv\Scripts\python.exe scripts/run_baseline.py --budget 300
```

All baseline runs automatically log to `results/experiments_summary.csv` and generate diagnostic plots in `results/plots/<experiment_id>/`.

---

## 4. Running the O3 Multi-Fidelity Optimizer

Execute the proposed multi-fidelity optimizer with early stopping and constrained Pareto selection:

```powershell
# Default 60s run with knee-point Pareto selection
.\.venv\Scripts\python.exe scripts/run_multifidelity.py --budget 60.0 --candidates 12 --seed 42

# Run with custom candidates and quality constraint
.\.venv\Scripts\python.exe scripts/run_multifidelity.py --budget 120.0 --candidates 16 --min-roc-auc 0.72 --strategy knee_point
```

Available strategies:
- `knee_point`: Selects the balanced candidate closest to the utopian point (max quality, min cost).
- `best_quality`: Selects candidate with highest validation ROC-AUC on the feasible Pareto frontier.
- `lowest_cost`: Selects candidate with lowest runtime/cost on the feasible Pareto frontier.

---

## 5. Generating the Review Presentation Deck

Regenerate the widescreen PowerPoint presentation deck for review:

```powershell
.\.venv\Scripts\python.exe scripts/generate_presentation.py
```
Output: `Review3_Testing_and_Results.pptx`.
