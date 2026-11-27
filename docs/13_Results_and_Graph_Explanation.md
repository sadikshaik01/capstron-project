# 13. Results and Graph Explanation

## Verified Experimental Comparison (Matched `seed=42`)
- **O2 Reference (120s, `31c450ee`):** `rf`, `15` trials, `120.050 s` runtime, Test ROC-AUC `0.79878`, ECE `0.00666`, Hardware Energy `null` (unsupported). *(Earlier 120s O2 run `903ce552` achieved `0.80601` in `120.708 s`.)*
- **O3 Multi-Fidelity (120s, `0a6a38e4`):** `cand_001_rf`, `22` evals (`12→6→3→1`), `28.7765 s` (`4.17×` faster), Test ROC-AUC `0.79746`, ECE `0.01474`.
- **O3 Multi-Fidelity (60s, `ad02e245`, `min_finalists=3`, `carbon_proxy_grams`):** `cand_001_rf`, `24` evals (`12→6→3→3`), `54.82 s`, Test ROC-AUC `0.79746`, Tuned Recall `51.70%` (`th=0.2045`), TDP Energy Proxy `182.73 J`, Carbon Proxy `0.02411 gCO₂`.

## Honest KPI Evaluation Table

| KPI | Target | Observed Result | Status |
|---|---|---|---|
| **KPI-1: Quality under budget** | $\ge +5\%$ relative ROC-AUC vs O2 | `0.79746` vs `0.79878` (`-0.165%`); vs `0.79091` at 60s (`+0.83%`) | **FAIL** (honestly reported) |
| **KPI-2: Time to target** | `p95 <= 80%` of O2 ($\ge 30$ trials) | Single-run `28.78 s` vs `120.05 s` (`24.0%`), `< 30` trials | **INCONCLUSIVE** |
| **KPI-3: Search regret** | $\le 80\%$ of O2 reference | `0.0000` finalist regret within O3; cross-system not aggregated | **PARTIAL** |
| **KPI-4: Calibration error** | $\text{ECE} \le 0.05$ and $\le$ O2 | `0.01474 <= 0.05` (O2 was `0.00666`) | **PASS (bound)** |
| **KPI-5: Energy per candidate** | $\le 80\%$ of O2 | O3 TDP proxy `182.73 J`; O2 hardware energy `null` | **INCONCLUSIVE / PROXY-ONLY** |
| **KPI-6: Selection stability** | Deterministic / stable selection | Consistently selects `cand_001_rf` (`seed=42`) | **PASS (fixed seed)** |

## How to Read the 12 Dashboard Graphs
- **Charts A & C (Model Performance & Quality vs Runtime):** Compare full-fidelity finalists; green marks the selected winner.
- **Chart B (Multi-Fidelity Progress):** Blue = kept/completed candidates; red = pruned early (`STOPPED_EARLY`).
- **Chart D (Pareto Front):** Top-left is ideal (high ROC-AUC, low cost). Cyan line links non-dominated models.
- **Chart E (ROC Curve) & Chart F (Confusion Matrix):** Shows ranking ability (`0.7975` AUC) and how threshold tuning increases True Positives (`234 → 547`).
- **Chart G (Feature Importance):** Longer bars mean larger ROC-AUC drop when shuffled on validation data.
- **Charts H & I (Energy & Carbon Proxy):** Show relative TDP estimates across finalists—never cite as physical meter readings.
- **Chart K (Threshold Sweep) & Chart L (Calibration Curve):** Show precision/recall/F1 trade-offs and probability reliability (`ECE = 0.01474`).
