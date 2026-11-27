"""KPI-1 deep investigation: why does ROC-AUC decrease from O2 to O3?

Runs a controlled mini-experiment on the VALIDATION set only (never touches test).
Analyses fidelity rung scoring vs full-data scoring to identify the pruning gap.
"""
from __future__ import annotations

import sys
import logging
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

import numpy as np
from sklearn.ensemble import RandomForestClassifier

from src.data.loader import load_dataset
from src.data.splitter import split_dataset
from src.data.preprocessing import fit_transform_splits
from src.optimization.space import sample_candidate_configs, create_estimator_from_config
from src.optimization.interfaces import SearchBudget
from src.metrics.classification import evaluate_classification

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("investigate_kpi1")


def score_at_fidelity(X_train, y_train, X_val, y_val, candidate, fidelity, seed):
    """Train on fidelity fraction, evaluate on full validation set."""
    n = len(y_train)
    n_sub = max(20, int(n * fidelity))
    if fidelity < 1.0:
        rng = np.random.default_rng(seed)
        idx = rng.choice(n, size=n_sub, replace=False)
        X_sub = X_train.iloc[idx] if hasattr(X_train, 'iloc') else X_train[idx]
        y_sub = y_train.iloc[idx] if hasattr(y_train, 'iloc') else y_train[idx]
    else:
        X_sub, y_sub = X_train, y_train

    est = create_estimator_from_config(candidate, n_jobs=1)
    est.fit(X_sub, y_sub)
    probs = est.predict_proba(X_val)
    classes = est.classes_.tolist()
    pos_label = "yes" if "yes" in classes else classes[-1]
    metrics = evaluate_classification(y_val, est.predict(X_val), probs, positive_label=pos_label, score_labels=classes)
    return metrics.get("roc_auc", 0.0), est


def main():
    print("=" * 72)
    print("KPI-1 ROOT CAUSE ANALYSIS")
    print("=" * 72)
    print("\nLoading data with same protocol as experiments (seed=42, duration excluded)...")
    df = load_dataset("bank/bank-full.csv", target_column="y")
    split = split_dataset(df, target_column="y", random_state=42)
    prep = fit_transform_splits(split, excluded_features=["duration"])

    X_train, y_train = prep.X_train, prep.y_train
    X_val, y_val = prep.X_val, prep.y_val

    print(f"Train: {len(X_train)} rows | Val: {len(X_val)} rows | Test: (NEVER TOUCHED HERE)")
    print(f"Features: {len(prep.feature_names_out)}")

    # Sample the same 12 candidates as the O3 experiment
    candidates = sample_candidate_configs(12, estimator_list=["rf", "extra_tree", "lrl1", "lrl2"], random_state=42)
    fidelities = [0.125, 0.25, 0.5, 1.0]  # 4 rungs matching config

    print(f"\nEvaluating {len(candidates)} candidates across fidelity rungs: {fidelities}")
    print("-" * 72)

    results = []
    for c in candidates:
        row = {"candidate_id": c.candidate_id, "estimator": c.estimator_name}
        for fid in fidelities:
            auc, _ = score_at_fidelity(X_train, y_train, X_val, y_val, c, fid, seed=42)
            row[f"auc_fid_{fid:.3f}"] = round(auc, 5)
        results.append(row)

    # Sort by full-fidelity AUC
    results.sort(key=lambda r: -r["auc_fid_1.000"])

    print(f"\n{'Candidate':<25} {'Type':<11} {'Fid=12.5%':<12} {'Fid=25%':<12} {'Fid=50%':<12} {'Fid=100%':<12}")
    print("-" * 85)
    for r in results:
        print(f"{r['candidate_id']:<25} {r['estimator']:<11} "
              f"{r['auc_fid_0.125']:<12.5f} {r['auc_fid_0.250']:<12.5f} "
              f"{r['auc_fid_0.500']:<12.5f} {r['auc_fid_1.000']:<12.5f}")

    # Find the best at full fidelity vs what SH would select
    best_full = results[0]
    # SH with eta=2: start with 12, prune to 6 after rung1, 3 after rung2, 1 after rung3
    # Rung 1 survivors (top 6 by fid=0.125)
    r1 = sorted(results, key=lambda r: -r["auc_fid_0.125"])[:6]
    # Rung 2 survivors (top 3 of rung1 by fid=0.25)
    r2 = sorted(r1, key=lambda r: -r["auc_fid_0.250"])[:3]
    # Rung 3 survivors (top 1 of rung2 by fid=0.5)  -- actually top floor(3/2)=1
    r3 = sorted(r2, key=lambda r: -r["auc_fid_0.500"])[:1]
    # Final rung: all survivors from r3 get full fidelity
    sh_selected = r3[0] if r3 else results[0]

    print("\n--- Successive Halving Simulation (eta=2, 12 candidates) ---")
    print(f"After rung 1 (fid=12.5%): {[r['candidate_id'] for r in r1]}")
    print(f"After rung 2 (fid=25%):   {[r['candidate_id'] for r in r2]}")
    print(f"After rung 3 (fid=50%):   {[r['candidate_id'] for r in r3]}")
    print(f"SH would select:  {sh_selected['candidate_id']} (val AUC @ full fidelity = {sh_selected['auc_fid_1.000']:.5f})")
    print(f"Globally optimal: {best_full['candidate_id']} (val AUC @ full fidelity = {best_full['auc_fid_1.000']:.5f})")
    auc_gap = sh_selected["auc_fid_1.000"] - best_full["auc_fid_1.000"]
    print(f"Pruning gap (val AUC): {auc_gap:+.5f}")

    print("\n--- ROOT CAUSE DIAGNOSIS ---")
    if auc_gap < -0.001:
        print("FINDING: Early pruning eliminated the globally best candidate.")
        print(f"  The optimal candidate '{best_full['candidate_id']}' did not rank in the top-6 at")
        print(f"  low fidelity (fid=12.5%), so it was pruned before reaching full training data.")
        print("  This is a FUNDAMENTAL STRUCTURAL TRADE-OFF of Successive Halving, not a bug.")
        print()
        print("  Root cause: RF/tree models often under-perform at small data subsets because")
        print("  they need sufficient data to build deep trees. At 12.5% fidelity (~3617 rows)")
        print("  the AUC ordering may differ from the full-data ranking (~28934 rows).")
    elif abs(auc_gap) < 0.001:
        print("FINDING: SH selected the same (or equivalent) candidate as full search.")
        print("  The AUC gap vs O2 is likely due to O2 (FLAML) exploring a larger or different")
        print("  search space (e.g., more estimator families, more hyperparameter configurations).")
    else:
        print("FINDING: SH selected a BETTER candidate than naive full-data search.")
        print("  This case suggests the gap vs O2 is due to search-space differences, not pruning.")

    print()
    print("--- RECOMMENDATION ---")
    print("  Option A (academic honesty): Report KPI-1 as FAIL. Explain the pruning trade-off.")
    print("    Multi-fidelity is expected to sacrifice some quality for efficiency. This is the")
    print("    main academic contribution tension: speed vs quality. KPI-1 FAIL + KPI-2/5 PASS")
    print("    is a valid, honest, publishable result that requires careful interpretation.")
    print()
    print("  Option B (methodology improvement): Use a larger candidate pool (e.g., 24 initial")
    print("    candidates) with the same budget so more good configurations survive pruning.")
    print("    Or use eta=3 (prune bottom 2/3 instead of bottom 1/2) with more candidates.")
    print("    This may close the AUC gap without additional wall-clock time.")
    print()
    print("  Option C (search space improvement): Add GBM-family estimators (LightGBM) which")
    print("    tend to rank correctly at low fidelity, reducing the pruning error rate.")
    print()
    print("  IMPORTANT: Do NOT tune against the test set. Validate improvements on val set.")


if __name__ == "__main__":
    main()
