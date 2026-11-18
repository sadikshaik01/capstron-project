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

Run the full verification suite:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

To run a specific test suite:

```powershell
# Test multi-fidelity optimizer and Pareto selection
.\.venv\Scripts\python.exe -m pytest tests/test_multifidelity.py -v

# Test the customer prediction CLI
.\.venv\Scripts\python.exe -m pytest tests/test_predict_customer.py -v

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

---

## 6. Interactive Customer Subscription Prediction

Predict whether a bank customer is likely to subscribe to a term deposit using the saved O3 model bundle (`results/models/o3_multifidelity_20261011T064029Z_a3d7789e.joblib`).

### 6a. Synthetic demonstration profile (labelled as synthetic)

```powershell
.\.venv\Scripts\python.exe scripts/predict_customer.py --sample
```

Expected output:
```
--------------------------------------------------------------
  SYNTHETIC DEMONSTRATION PROFILE  —  NOT a real customer record.
--------------------------------------------------------------

  P(subscribe = yes)            : 0.0837  (8.4%)
  Decision @ threshold 0.50     : NO
  Decision @ threshold 0.2591  : NO
    \- Validation-optimised threshold (maximises F1 on held-out split)

  Inference latency             : ~20 ms

--------------------------------------------------------------
  Global permutation importance  (metric: roc_auc, 5 repeats, validation set)
  !  This reflects the model's general reliance on each feature
     across the validation dataset.  It is NOT a local explanation
     for this individual prediction (no SHAP/LIME was run).
...
```

### 6b. Supply individual flags directly

```powershell
.\.venv\Scripts\python.exe scripts/predict_customer.py `
    --age 42 --job management --marital married `
    --education tertiary --default no --balance 3000 `
    --housing yes --loan no --contact cellular `
    --day 10 --month jun --campaign 2 --pdays -1 `
    --previous 0 --poutcome unknown
```

### 6c. Load a customer record from a JSON file

```powershell
.\.venv\Scripts\python.exe scripts/predict_customer.py --input-json customer.json
```

`customer.json` must contain a JSON object with all 15 required keys:
`age`, `job`, `marital`, `education`, `default`, `balance`, `housing`, `loan`,
`contact`, `day`, `month`, `campaign`, `pdays`, `previous`, `poutcome`.

### 6d. Interactive mode (prompted entry)

```powershell
.\.venv\Scripts\python.exe scripts/predict_customer.py --interactive
```

The script will prompt for each of the 15 attributes with accepted values shown.

### 6e. Use a specific model bundle

```powershell
.\.venv\Scripts\python.exe scripts/predict_customer.py --sample `
    --model results/models/o3_multifidelity_20261011T064029Z_a3d7789e.joblib
```

### Required feature schema (15 features, excluding `duration`)

| Feature     | Type        | Allowed values / range                                                        |
|-------------|-------------|--------------------------------------------------------------------------------|
| `age`       | numeric     | 18–120                                                                         |
| `job`       | categorical | admin., blue-collar, entrepreneur, housemaid, management, retired, self-employed, services, student, technician, unemployed, unknown |
| `marital`   | categorical | divorced, married, single                                                      |
| `education` | categorical | primary, secondary, tertiary, unknown                                          |
| `default`   | categorical | no, yes                                                                        |
| `balance`   | numeric     | -20000–200000                                                                  |
| `housing`   | categorical | no, yes                                                                        |
| `loan`      | categorical | no, yes                                                                        |
| `contact`   | categorical | cellular, telephone, unknown                                                   |
| `day`       | numeric     | 1–31                                                                           |
| `month`     | categorical | jan, feb, mar, apr, may, jun, jul, aug, sep, oct, nov, dec                    |
| `campaign`  | numeric     | 1–999                                                                          |
| `pdays`     | numeric     | -1–999 (−1 means not previously contacted)                                    |
| `previous`  | numeric     | 0–999                                                                          |
| `poutcome`  | categorical | failure, other, success, unknown                                               |

---

## 7. CSV Batch Prediction

Run predictions for multiple customer records from an input CSV file.

```powershell
.\.venv\Scripts\python.exe scripts/predict_customer.py `
    --batch data/customers.csv `
    --output results/predictions_output.csv
```

**Safety rules:**
- The input CSV is **never overwritten**. `--output` must differ from `--batch`.
- The input CSV must contain all 15 required feature columns (column order does not matter).
- Original columns are preserved in the output; three new columns are appended:
  - `predicted_probability` – P(subscribe=yes), a float in [0, 1]
  - `prediction_default_th0_50` – "yes"/"no" at threshold 0.50
  - `prediction_optimal_th` – "yes"/"no" at the saved validation threshold (0.2591)

Example:
```
age,job,...,predicted_probability,prediction_default_th0_50,prediction_optimal_th,optimal_threshold
42,management,...,0.3124,no,yes,0.2591
55,retired,...,0.0711,no,no,0.2591
```

---

## 8. Business-Impact Scenario Calculator

Display a business-impact scenario report using the saved model's test-set
precision and recall. All figures are projections based on stated assumptions.
No actual savings or conversions are claimed.

```powershell
# Standalone report with default assumptions
.\.venv\Scripts\python.exe scripts/predict_customer.py --business-impact

# Combined with a single-customer prediction
.\.venv\Scripts\python.exe scripts/predict_customer.py --sample --business-impact

# Combined with batch prediction
.\.venv\Scripts\python.exe scripts/predict_customer.py `
    --batch results/batch_test_input.csv `
    --output results/batch_test_output.csv `
    --business-impact
```

**Default assumptions (configurable by editing `predict_customer.py`):**
- Campaign outreach size: 10,000 customers
- Cost per phone contact: $5.00
- Revenue per new deposit: $150.00
- Baseline conversion rate: 11.7% (from dataset statistics, unaided outreach)

**Model metrics used (MEASURED on held-out test split, n=9,043):**
- Precision at threshold 0.2591: 47.9%
- Recall at threshold 0.2591: 47.4%

---

## 9. Known Limitations

- **Global importance ≠ local explanation.** The feature importance shown in single-customer
  predictions is computed from permutation importance across the validation dataset.
  It does not explain why the model gave a specific score to a specific customer.
  For local explanations, SHAP or LIME would need to be run separately.

- **Optimal threshold applies to this model only.** The threshold 0.2591 was chosen to
  maximise F1 on the validation split. A different campaign goal (e.g., maximise recall
  at the expense of precision) would require re-selecting a different threshold.

- **Business-impact figures are illustrative.** The calculator uses declared assumptions.
  Actual campaign results depend on factors not captured in the model (caller quality,
  economic conditions, seasonality, etc.).

- **No real-time scoring API.** The CLI requires a local Python environment and the
  saved `.joblib` bundle. Deployment to a REST service or scoring pipeline would require
  additional infrastructure work.
