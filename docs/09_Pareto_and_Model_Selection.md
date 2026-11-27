# 09. Pareto and Model Selection

Implemented in `src/optimization/pareto.py` (`constrained_pareto_selection`).

## Step 1: Hard Feasibility Filtering (`check_candidate_constraints`)
Every full-fidelity candidate is checked against operational constraints (e.g., `min_roc_auc: 0.70`, optional `max_ece`, `max_runtime_seconds`, `max_energy_proxy_joules`, `max_carbon_proxy_grams`).
- If **zero** candidates satisfy all constraints, the system **abstains** (`selected_candidate = None`, verified by `AC-2`).

## Step 2: Pareto Dominance (`dominates` & `extract_pareto_frontier`)
Candidate $A$ **Pareto-dominates** candidate $B$ if $A$ is at least as good in quality (`roc_auc`) AND no worse in cost (`wall_clock_seconds`, `energy_proxy_joules`, or `carbon_proxy_grams`), and strictly better in at least one. Non-dominated candidates form the **Pareto Frontier**.

## Step 3: Selection Strategy (`knee_point`, `best_quality`, `lowest_cost`)
- `knee_point` (default): Normalizes quality and cost to `[0, 1]` and picks the frontier candidate with minimum Euclidean distance to the utopian point `(quality=1.0, cost=0.0)`.
- In run `ad02e245` (`cost_metric=carbon_proxy_grams`), `cand_001_rf` (`0.79833` val AUC, `0.02411 gCO₂`) dominated `cand_009_rf` (`0.7897`, `0.03271 gCO₂`) and `cand_005_rf` (`0.78532`, `0.06271 gCO₂`), so `cand_001_rf` was selected with full rejection audit logs.
