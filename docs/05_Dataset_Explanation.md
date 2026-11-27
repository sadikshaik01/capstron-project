# 05. Dataset Explanation

## Dataset Identity & Provenance
- **Name:** UCI Bank Marketing Dataset (`bank/bank-full.csv`)
- **Source:** UCI Machine Learning Repository (Moro et al., 2014 — Portuguese banking telemarketing campaigns)
- **Size:** **45,211 rows × 17 raw columns** (`;` delimiter)
- **Target Column:** `y` (`"no"` = `39,922` / `88.3%`, `"yes"` = `5,289` / `11.7%`)

## Complete Feature Reference Table (17 Raw Columns)

| # | Column | Type | Meaning | Policy |
|---|---|---|---|---|
| 1 | `age` | Numeric | Client age in years | Included |
| 2 | `job` | Categorical | Type of job (`admin.`, `management`, `technician`, etc.) | Included |
| 3 | `marital` | Categorical | `married`, `single`, `divorced` | Included |
| 4 | `education` | Categorical | `primary`, `secondary`, `tertiary`, `unknown` | Included |
| 5 | `default` | Categorical | Has credit in default? (`yes`, `no`) | Included |
| 6 | `balance` | Numeric | Average yearly balance in EUR | Included |
| 7 | `housing` | Categorical | Has housing loan? (`yes`, `no`) | Included |
| 8 | `loan` | Categorical | Has personal loan? (`yes`, `no`) | Included |
| 9 | `contact` | Categorical | Contact communication type (`cellular`, `telephone`, `unknown`) | Included |
| 10 | `day` | Numeric | Last contact day of month (1–31) | Included |
| 11 | `month` | Categorical | Last contact month (`jan`–`dec`) | Included |
| 12 | `duration` | Numeric | Last contact call duration in seconds | **EXCLUDED (Target Leakage)** |
| 13 | `campaign` | Numeric | Number of contacts during this campaign | Included |
| 14 | `pdays` | Numeric | Days since last contact (`-1` means not previously contacted) | Included |
| 15 | `previous` | Numeric | Number of contacts before this campaign | Included |
| 16 | `poutcome` | Categorical | Outcome of previous campaign (`unknown`, `failure`, `success`, `other`) | Included |
| 17 | `y` | Target | Did client subscribe to term deposit? (`yes`/`no`) | Target |

## Why `duration` Is Excluded (Target Leakage)
You only know how long a phone call lasted **after the call ends**—at which point you already know whether the customer said `"yes"` or `"no"`. Including `duration` produces an unrealistic ROC-AUC (`>0.93`) that cannot work before dialing a customer. Therefore, `excluded_features: ["duration"]` is enforced in both `configs/baseline.yaml` and `configs/multifidelity.yaml`.
