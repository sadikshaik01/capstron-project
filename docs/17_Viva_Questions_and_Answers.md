# 17. Viva Questions and Answers

This document prepares you for faculty questions during your capstone project review, defense, and viva examination. Every answer provides both a clear, high-level intuitive summary and the exact technical, algorithmic, and code-level details.

---

### Q1. Why not use standard Grid Search or Random Search?
- **Intuitive Answer:** Grid Search tests every candidate model on 100% of the training dataset. If you have 12 model configurations, it trains all 12 on all data, which exhausts your compute budget (e.g., 60 seconds) on obviously unpromising models.
- **Technical Answer:** Grid Search has computational complexity $\mathcal{O}(|\Theta| \cdot N)$, allocating full dataset resources ($N=28,934$ training samples) uniformly across candidates. In contrast, our Multi-Fidelity Successive Halving algorithm allocates a minimal initial fidelity ($f_{\min} = 12.5\%$, $3,616$ samples) to all 12 candidates in Rung 0, quickly identifies poor models, and promotes only the top $50\%$ ($\eta = 2.0$) to higher rungs. Bad models are eliminated after consuming under 1 second each.
- **Code Reference:** `src/optimization/successive_halving.py` (`SuccessiveHalver.run()`).

---

### Q2. What is Multi-Fidelity Optimization, and how does it save time?
- **Intuitive Answer:** It works like preliminary job interviews. Instead of giving every applicant an expensive 4-hour test, you give everyone a 10-minute quiz. Only the best performers move on to longer tests, and only the top finalists take the full exam.
- **Technical Answer:** Multi-fidelity optimization approximates the objective function using cheaper, lower-fidelity proxies. In our implementation, fidelity is the subsample ratio $f_r \in \{0.125, 0.25, 0.50, 1.0\}$. Candidate progression follows:
  - **Rung 0 ($f=0.125$):** 12 candidates evaluated on 3,616 rows.
  - **Rung 1 ($f=0.250$):** Top 6 candidates promoted, evaluated on 7,233 rows.
  - **Rung 2 ($f=0.500$):** Top 3 candidates promoted, evaluated on 14,467 rows.
  - **Rung 3 ($f=1.000$):** Top 3 finalists evaluated on full 28,934 rows (`min_finalists=3`).
  - Total evaluations: 24 evaluations, with 9 candidate prunings.
  - **Result:** O3 search finishes in **28.78 s** (`min_finalists=1`) or **54.82 s** (`min_finalists=3`), achieving comparable ROC-AUC (`0.79746` vs O2's `0.79878` in `120.05 s`), representing a **4.17× speedup**.
- **Code Reference:** `src/experiments/multifidelity_experiment.py`, `configs/multifidelity.yaml`.

---

### Q3. Why is ROC-AUC used as the optimization metric instead of Accuracy?
- **Intuitive Answer:** In bank marketing, 88.3% of customers decline term deposits (say "no"). A trivial model that always predicts "no" achieves 88.3% accuracy while catching zero subscribers. Accuracy is deceptive under severe class imbalance.
- **Technical Answer:** The Bank Marketing dataset has an 88.3% / 11.7% class imbalance. Accuracy assigns equal weight to false positives and false negatives. ROC-AUC evaluates the ranking capability of the model across all possible classification thresholds:
  $$\text{ROC-AUC} = \int_{0}^{1} \text{TPR}(\text{FPR}^{-1}(t)) \, dt$$
  It equals the Wilcoxon-Mann-Whitney probability $P(S(\text{positive}) > S(\text{negative}))$. It is insensitive to class prevalence and evaluates discrimination performance without fixing an arbitrary decision threshold during search.
- **Code Reference:** `src/metrics/classification.py` (`compute_classification_metrics()`), `configs/multifidelity.yaml` (`metric: roc_auc`).

---

### Q4. What happens at the default 0.50 threshold versus your tuned optimal threshold?
- **Intuitive Answer:** At the standard 0.50 probability cutoff, the model is too timid and misses almost 78% of the people who would subscribe. By tuning the threshold on the validation split to 0.2045, we more than double the number of true subscribers caught.
- **Technical Answer:** Look at the verified test set ($N=9,043$) confusion matrices from experiment `ad02e245`:
  - **Default 0.50 Threshold:**
    - True Negatives (TN): 7,860 | False Positives (FP): 125
    - False Negatives (FN): 824 | **True Positives (TP): 234**
    - Precision: $65.18\%$ | **Recall: $22.12\%$** | F1: $0.3303$
  - **Optimal Tuned Threshold ($0.2045$, maximizing validation F1):**
    - True Negatives (TN): 7,357 | False Positives (FP): 628
    - False Negatives (FN): 511 | **True Positives (TP): 547**
    - Precision: $46.55\%$ | **Recall: $51.70\%$** | **F1: $0.4899$**
  - **Impact:** True positives increase from 234 to 547 (**+133.7% increase** in subscribers identified) with an absolute Recall jump of $+29.58$ percentage points (+134% relative) and F1 gain of $+48.3\%$ relative.
- **Code Reference:** `src/experiments/multifidelity_experiment.py`, `src/metrics/classification.py` (`optimize_threshold_f1()`).

---

### Q5. Why was the call `duration` feature excluded, and how was data leakage prevented?
- **Intuitive Answer:** Call duration is only known *after* a phone conversation ends. If a customer is convinced and talks for 40 minutes, duration is high. Before making the call, duration is 0. If we include it, the model relies on future information that is impossible to have at prediction time.
- **Technical Answer:** Including `duration` introduces **target leakage** (temporal leakage). The UCI dataset documentation explicitly warns: *"duration: last contact duration, in seconds (numeric). Important note: this attribute highly affects the output target... yet, the duration is not known before a call is performed. Hence, this input should only be included for benchmark purposes and must be discarded if the intention is to have a realistic predictive model."*
  - **Three-way Disjoint Partitioning:** The 45,211 rows are split into Training (64%, 28,934), Validation (16%, 7,234), and Test (20%, 9,043) with stratification on target `y` using fixed seed 42.
  - **Leakage Prevention:** `duration` is excluded from all candidate training (`DEFAULT_EXCLUDED_FEATURES = ("duration",)`).
  - Preprocessing encoders and scalers are fitted **only** on the training split and transformed onto validation/test splits.
  - Decision threshold is tuned **strictly** on the validation split and frozen before evaluating on the held-out test split.
- **Code Reference:** `src/data/splitter.py` (`split_dataset()`), `src/data/preprocessing.py` (`fit_transform_splits()`).

---

### Q6. Are your energy and carbon figures measured or estimated?
- **Intuitive Answer:** They are transparent **software proxy estimates**, NOT physical wall-socket meter readings, because consumer Windows laptops lack Intel RAPL or IPMI hardware sensors.
- **Technical Answer:** `EnergyTracker` (`src/experiments/telemetry.py`) queries hardware interfaces. When running on Windows AMD64 laptops, it honestly flags `hardware_unsupported` and `is_measured=False`. Rather than fabricating numbers, we compute a standardized thermal design power (TDP) proxy model:
  $$u = \min\left(1.0, \frac{\text{CPU\%}}{100 \cdot N_{\text{cores}}}\right)$$
  $$P = P_{\text{idle}} + (P_{\text{TDP}} - P_{\text{idle}}) \cdot u \quad (P_{\text{idle}}=15\text{W},\; P_{\text{TDP}}=65\text{W})$$
  $$E = P \cdot t_{\text{runtime}} \quad (\text{Joules})$$
  $$C = \left(\frac{E}{3.6 \times 10^6}\right) \cdot I_{\text{grid}} \quad (I_{\text{grid}} = 475.0\text{ gCO}_2/\text{kWh})$$
  - In `ad02e245`, O3 candidate `cand_001_rf` consumed $182.73\text{ J}$ and emitted $0.02411\text{ gCO}_2$.
- **Code Reference:** `src/optimization/pareto.py` (`compute_energy_carbon_proxy()`), `src/experiments/telemetry.py`.

---

### Q7. How does Constrained Pareto Model Selection work?
- **Intuitive Answer:** Instead of blindly picking the model with the absolute highest accuracy regardless of its compute cost or carbon footprint, we filter out models that fail minimum quality standards, then find the model closest to the ideal "sweet spot" of top quality and lowest cost.
- **Technical Answer:** Constrained Pareto Selection optimizes a 2D trade-off: Quality ($q = \text{ROC-AUC}$) versus Cost ($c = \text{carbon\_proxy\_grams}$ or $\text{energy\_proxy\_joules}$ or $\text{runtime\_seconds}$).
  1. **Constraint Filtering:** Discards any candidate with $\text{ROC-AUC} < 0.70$ or latency $> 200\text{ ms}$. If all violate constraints, it safely abstains (`selected = None`, verified in `AC-2`).
  2. **Pareto Dominance:** A candidate $A$ dominates $B$ if $q_A \ge q_B$ and $c_A \le c_B$ with at least one strict inequality. Non-dominated candidates form the Pareto Frontier.
  3. **Utopian Knee-Point Distance:** Metrics are normalized to $[0, 1]$: $\tilde{q} = \frac{q - q_{\min}}{q_{\max} - q_{\min}}$, $\tilde{c} = \frac{c - c_{\min}}{c_{\max} - c_{\min}}$. The optimal candidate minimizes Euclidean distance to the utopian point $(1, 0)$:
     $$d = \sqrt{(1 - \tilde{q})^2 + \tilde{c}^2}$$
- **Code Reference:** `src/optimization/pareto.py` (`constrained_pareto_selection()`).

---

### Q8. Why did KPI-1 (+5% ROC-AUC over baseline) FAIL, and is this acceptable for a capstone?
- **Intuitive Answer:** Yes, it is scientifically honest. Multi-fidelity optimization is designed for efficiency under limited budgets. Our algorithm trades a negligible fraction of AUC (-0.165%) to run 4.17× faster and use 76% less energy. Reporting this failure honestly demonstrates academic integrity.
- **Technical Answer:**
  - KPI-1 target: O3 ROC-AUC $\ge 1.05 \times \text{O2 baseline}$ ($+5\%$ relative).
  - Actual outcome: O3 achieved $0.79746$, while the matched 120s O2 FLAML baseline achieved $0.79878$ (a relative difference of $-0.165\%$).
  - **Scientific Explanation:** Machine learning models have an irreducible Bayes error rate dictated by dataset noise and the absence of `duration`. No hyperparameter search can conjure signal that does not exist in demographic and economic indicators alone.
  - Furthermore, O3 used only **28.78 s** vs O2's **120.05 s** (KPI-2 PASS: 24% of budget).
  - Fabricating results would violate academic integrity; our acceptance suite explicitly marks `KPI-1: FAIL` while passing all functional acceptance criteria (AC-1..4) and negative tests (NT-1..6).
- **Code Reference:** `src/experiments/acceptance.py`, `results/acceptance/acceptance_report.json`.

---

### Q9. What are Condition Slices, and why are they important for fairness?
- **Intuitive Answer:** An overall accuracy or AUC of 0.80 does not mean the model works equally well for all customers. Condition slices check whether the model discriminates against seniors, young people, or people with housing loans.
- **Technical Answer:** Aggregate metrics mask subpopulation disparities. `evaluate_condition_slices()` evaluates the selected model across slice partitions:
  - **Age Groups:** Young ($<30$), Middle-aged ($30-60$), Senior ($>60$).
  - **Socio-Economic:** Housing loan (`yes` vs `no`), Personal loan (`yes` vs `no`), Default history.
  - Slices are audited against a disparity threshold ($\Delta \le 0.15$ ROC-AUC).
- **Code Reference:** `src/metrics/slices.py` (`evaluate_condition_slices()`).

---

### Q10. What are Acceptance Criteria (AC-1..4) and Negative Tests (NT-1..6)?
- **Summary Table:**

| Test ID | Name | What It Verifies | Code Location |
|---|---|---|---|
| **AC-1** | Representative Operation | 64/16/20 disjoint stratified split, 0 index overlap | `src/experiments/acceptance.py` |
| **AC-2** | Boundary & Safe Degraded Abstention | Returns `None` when all models violate hard constraints | `src/experiments/acceptance.py` |
| **AC-3** | Leakage-Resistant Preprocessing | Duration excluded; demographic slices evaluated | `src/experiments/acceptance.py` |
| **AC-4** | Frozen Resource Envelope | Software metadata, seed=42, budget=60s verified | `src/experiments/acceptance.py` |
| **NT-1** | Multi-Fidelity Contribution | Candidate pruning verified; 24 evals under budget | `src/experiments/acceptance.py` |
| **NT-2** | Interface State & Error Recovery | Corrupted CSV / schema exceptions caught gracefully | `src/experiments/acceptance.py` |
| **NT-3** | Out-of-Scope Rejection | Predict API rejects records with missing fields (HTTP 400) | `src/experiments/acceptance.py` |
| **NT-4** | Implementation Independence | Successive Halving & Pareto logic independent of FLAML | `src/experiments/acceptance.py` |
| **NT-5** | Unequal Comparison Budget | Rejects comparisons if seeds, budgets, or splits differ | `src/experiments/acceptance.py` |
| **NT-6** | Uncertainty & Operational Cost | Energy and carbon proxies calculated with declared model | `src/experiments/acceptance.py` |
