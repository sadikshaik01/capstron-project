# 06. Data Preprocessing

## Step 1: Validation (`src/data/validator.py`)
`validate_bank_marketing_dataset()` checks required columns, target values (`{"no", "yes"}`), numeric ranges (`age`, `campaign`, etc.), and categorical domains before any split occurs.

## Step 2: Deterministic Stratified Split (`src/data/splitter.py`)
`split_dataset(df, target_column="y", train_size=0.64, validation_size=0.16, test_size=0.20, random_state=42)` performs a two-stage stratified split:
- **Training (`64%`):** **28,934** rows — used for fitting preprocessing, training models, and Successive Halving rungs.
- **Validation (`16%`):** **7,234** rows — used for scoring candidates, Pareto selection, permutation importance, and threshold tuning.
- **Held-Out Test (`20%`):** **9,043** rows — evaluated **strictly once** at the end.

Zero overlap is verified programmatically via `split.assert_no_overlap()` and `split.assert_target_is_excluded()`.

## Step 3: Train-Only `ColumnTransformer` (`src/data/preprocessing.py`)
`fit_transform_splits()` builds a `ColumnTransformer` on `X_train` **only**:
- **6 Numeric Columns (`age`, `balance`, `day`, `campaign`, `pdays`, `previous`):** `SimpleImputer(strategy="median")` (`StandardScaler` is disabled via `scale_numeric: false`).
- **9 Categorical Columns (`job`, `marital`, `education`, `default`, `housing`, `loan`, `contact`, `month`, `poutcome`):** `SimpleImputer(strategy="constant", fill_value="__missing__")` $\rightarrow$ `OneHotEncoder(handle_unknown="ignore")`.
- **Output:** `50` transformed numeric/one-hot features (`28,934 × 50`, `7,234 × 50`, `9,043 × 50`).
- **Why train-only?** Fitting imputers/encoders on validation or test rows would leak test distribution statistics into training.
