# Dataset Card: UCI Bank Marketing (Primary Benchmark)

## 1. Overview
- **Dataset Name**: Bank Marketing
- **Source**: UCI Machine Learning Repository / Moro et al. (2014), *A Data-Driven Approach to Predict the Success of Bank Telemarketing*, Decision Support Systems.
- **Primary File**: `bank/bank-full.csv` (semicolon-delimited)
- **Alternate / Enriched File**: `bank-additional/bank-additional/bank-additional-full.csv` (with macro-economic social indicators)
- **Task Type**: Binary Tabular Classification
- **Total Instances**: 45,211 rows
- **Total Features**: 16 input features (before preprocessing/encoding)
- **Target Variable**: `y` (binary: `"no"` / `"yes"`)

---

## 2. Target Variable & Class Distribution
The dataset exhibits significant class imbalance typical of telemarketing deposit campaigns:

| Target Class | Count | Percentage |
| :--- | :--- | :--- |
| `no` (Did not subscribe to term deposit) | 39,922 | 88.30% |
| `yes` (Subscribed to term deposit) | 5,289 | 11.70% |
| **Total** | **45,211** | **100.00%** |

---

## 3. Feature Descriptions & Data Types

### Numerical Features (7)
1. `age`: Client age (years, numeric).
2. `balance`: Average yearly balance in euros (numeric).
3. `day`: Last contact day of the month (numeric, 1–31).
4. `duration`: Last contact duration in seconds (numeric) — **EXCLUDED IN PRIMARY EXPERIMENT (Leakage)**.
5. `campaign`: Number of contacts performed during this campaign for this client (numeric).
6. `pdays`: Number of days since last contact from a previous campaign (`-1` means not previously contacted).
7. `previous`: Number of contacts performed before this campaign for this client (numeric).

### Categorical Features (9)
1. `job`: Type of job (`admin.`, `blue-collar`, `entrepreneur`, `housemaid`, `management`, `retired`, `self-employed`, `services`, `student`, `technician`, `unemployed`, `unknown`).
2. `marital`: Marital status (`divorced`, `married`, `single`, `unknown`).
3. `education`: Education level (`primary`, `secondary`, `tertiary`, `unknown`).
4. `default`: Has credit in default? (`no`, `yes`).
5. `housing`: Has housing loan? (`no`, `yes`).
6. `loan`: Has personal loan? (`no`, `yes`).
7. `contact`: Contact communication type (`cellular`, `telephone`, `unknown`).
8. `month`: Last contact month of year (`jan`, `feb`, `mar`, ..., `nov`, `dec`).
9. `poutcome`: Outcome of the previous marketing campaign (`failure`, `other`, `success`, `unknown`). The primary `bank-full.csv` uses `other`; `nonexistent` belongs to a different Bank Marketing variant and is not a valid category for this primary file.

---

## 4. Target Leakage Analysis & Exclusion Decision

### The `duration` Feature
- **Nature of Feature**: Records call length in seconds during the actual telemarketing interaction.
- **Leakage Risk**: As highlighted in the UCI dataset documentation:
  > *"This attribute highly affects the output target (e.g., if duration=0 then y='no'). Yet, the duration is not known before a call is performed. Also, after the end of the call y is obviously known. Thus, this input should only be included for benchmark purposes and should be discarded if the intention is to have a realistic predictive model."*
- **Decision**: In our framework, `duration` is **strictly excluded** by default (`DEFAULT_EXCLUDED_FEATURES = ("duration",)`) during feature selection, model search, and test evaluation. This ensures that the AutoML models reflect genuine pre-contact decision support.

---

## 5. Preprocessing & Partitioning Protocol
- **Partitioning**: 64% Train (28,934 samples), 16% Validation (7,234 samples), 20% Held-Out Test (9,043 samples).
- **Stratification**: Both split stages are stratified by target `y`.
- **Imputation**: Numeric features imputed with median; categorical missing labels filled with constant `__missing__`.
- **Encoding**: One-Hot Encoding (`handle_unknown='ignore'`).
- **Leakage Prevention**: All transformer parameters (medians, one-hot category vocabularies) are fitted **strictly on the 64% training partition**. Validation and test matrices are strictly transformed using the frozen preprocessor.

---

## 6. Provenance and evidence limitations

- **Observed primary-file digest:**
  `sha256:d1513ec63b385506f7cfce9f2c5caa9fe99e7ba4e8c3fa264b3aaf0f849ed32d`.
- **Citation/source:** Local `bank/bank-names.txt` attributes the dataset to the
  UCI Bank Marketing source and requests citation. The repository does not retain
  a verified download URL, access date, or explicit licence/permission record;
  those fields remain **pending**, rather than inferred.
- **Partition status:** The seed-42 64/16/20 partitions are reproducible and
  disjoint, but historical artifacts show that the fixed test partition has been
  evaluated more than once. It must therefore be treated as a development/
  historical evaluation partition, not a newly untouched independent acceptance
  set.
- **Acceptance use:** An assessor-controlled or demonstrably unexposed partition,
  with a recorded partition fingerprint, is required before reporting independent
  final acceptance results. See [EVIDENCE_MANIFEST.md](EVIDENCE_MANIFEST.md).
