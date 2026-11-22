# Deliverable D3: Research Contribution Specification (O3 & O4)

**Project Title:** A Budget-Aware Automated Machine Learning Framework with Multi-Fidelity Optimization and Explainable Model Selection  
**Project ID:** KLCAP-2026-00160  
**Target Milestone:** Objectives 3 & 4 (O3/O4) Core Algorithmic Contributions  

---

## 1. Algorithmic Formulation: Successive Halving Multi-Fidelity Search

The fundamental research contribution of this project is an engineered, budget-aware multi-fidelity search controller that replaces brute-force full-dataset evaluations with disciplined subset promotion.

### Mathematical Specification
Given a candidate pool of $N$ configurations $\mathcal{C} = \{c_1, c_2, \dots, c_N\}$ sampled from the search space $\Omega$, the algorithm iterates through $R$ discrete fidelity rungs:
$$r \in \{0, 1, \dots, R-1\}, \quad \text{where } \text{fidelity } f_r = f_{\min} \cdot \eta^r \le f_{\max}$$

- **Fidelity Definition:** Fractional subset size of the training split $D_{\text{train}}$. In our setup:
  - Rung 0: $f_0 = 12.5\%$ of data ($n=3,616$ samples)
  - Rung 1: $f_1 = 25.0\%$ of data ($n=7,233$ samples)
  - Rung 2: $f_2 = 50.0\%$ of data ($n=14,467$ samples)
  - Rung 3: $f_3 = 100.0\%$ of data ($n=28,934$ samples)
- **Elimination Rate:** $\eta = 2.0$. At the conclusion of rung $r$, candidates are ranked by validation score $S_{\text{val}}(c)$, and only the top $1/\eta$ candidates are promoted:
  $$|\mathcal{C}_{r+1}| = \left\lfloor \frac{|\mathcal{C}_r|}{\eta} \right\rfloor$$
- **Strict Budget Enforcement:** The controller continuously monitors elapsed wall-clock time after each candidate trial. If $t_{\text{elapsed}} \ge B_{\text{wall}}$, search halts immediately without corrupting candidate states.

---

## 2. Multi-Objective Constrained Pareto Selection

Rather than selecting a model solely on the highest raw validation score, our framework constructs the empirical Pareto frontier across competing objectives:
1. **Predictive Quality ($Q$):** Validation ROC-AUC (maximization objective).
2. **Computational Cost ($C$):** Wall-clock execution time and peak memory (minimization objective).

### Dominance Definition
A candidate $c_a$ Pareto-dominates candidate $c_b$ ($c_a \succ c_b$) if and only if:
$$Q(c_a) \ge Q(c_b) \quad \text{and} \quad C(c_a) \le C(c_b) \quad \text{with at least one strict inequality.}$$

### Constraint Filtering & Knee-Point Extraction
1. **Hard Operational Constraints:** Candidates violating predefined operational limits (e.g., $Q(c) < \tau_{\min}$) are marked infeasible with causal audit logs.
2. **Degraded Mode & Abstention:** If all candidates violate constraints, the system abstains from selection rather than deploying a sub-par pipeline.
3. **Knee-Point Selection:** On the non-dominated feasible frontier, the selected model $c^*$ is identified by minimizing the normalized Euclidean distance to the theoretical "utopian point" $(Q_{\max}, C_{\min})$:
   $$c^* = \arg\min_{c \in \mathcal{P}_{\text{feasible}}} \sqrt{\left(1 - \frac{Q(c) - Q_{\min}}{Q_{\max} - Q_{\min}}\right)^2 + \left(\frac{C(c) - C_{\min}}{C_{\max} - C_{\min}}\right)^2}$$

---

## 3. Decision Threshold Optimization (Recall Recovery)

In telemarketing deposit acquisition, the cost of a missed subscriber (false negative) significantly exceeds the cost of a wasted phone call (false positive). Traditional AutoML adheres blindly to $th=0.50$, causing recall collapse (~19.6%).

Our framework calculates the optimal threshold $th^*$ purely on the held-out validation set to maximize F1-score:
$$th^* = \arg\max_{th \in (0, 1)} F_1(y_{\text{val}}, \mathbb{I}(P_{\text{val}} \ge th))$$

Empirical result on held-out test data:
- Threshold $th=0.50$: Precision = 64.9%, **Recall = 23.8%**, F1 = 0.3486
- Tuned Threshold $th^*=0.2591$: Precision = 47.9%, **Recall = 47.4%**, **F1 = 0.4767**
- **Recall Gain:** **+99.2% relative improvement** in capturing deposit subscribers without test split leakage.

---

## 4. Controlled Comparative Results: O2 Baseline vs. O3 Proposed

Comparison under equal 120-second resource envelopes on identical hardware:

| Parameter / Metric | O2 FLAML Reference | O3 Multi-Fidelity Proposed | Delta / Research Impact |
| :--- | :---: | :---: | :---: |
| **Search Budget** | 120.0 s | 120.0 s | Identical resource limit |
| **Search Runtime** | 120.71 s | **28.78 s** | **4.17× faster search (24% of O2)** |
| **Evaluations** | 16 | 22 across 4 rungs | Pruned 6, then 3, then 2 candidates early |
| **Selected Model** | Random Forest (`rf`) | Random Forest (`rf`) | Both selected Random Forest |
| **Test ROC-AUC** | 0.8060 | 0.7975 | -0.0085 (-1.05% relative) |
| **Test Accuracy** | 0.8934 | 0.8958 | +0.0024 (+0.27%) |
| **Test F1 (Default th=0.50)** | 0.3004 | 0.3486 | +0.0482 (+16.0%) |
| **Test F1 (Tuned th=0.2591)** | Not implemented | **0.4767** | **+58.7% over default F1** |
| **Test Recall (Tuned)** | Not implemented | **0.4745 (47.5%)** | **+142% over baseline recall** |
| **Calibration Error (ECE)** | 0.0108 | 0.0141 | Both ≤ 0.05 domain bound |
| **Energy Proxy (Accepted)** | 780.4 J | **189.2 J** | **-75.7% lower energy footprint** |
| **Carbon Proxy (Accepted)** | 0.1030 gCO₂ | **0.0249 gCO₂** | **-75.7% lower carbon emissions** |
