#!/usr/bin/env python3
"""CLI runner for the O3 Multi-Fidelity Optimization & Constrained Selection pipeline."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.experiments.multifidelity_experiment import run_multifidelity_experiment


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run O3 Multi-Fidelity Optimization & Constrained Pareto Selection."
    )
    parser.add_argument("--config", default="configs/baseline.yaml", help="Path to config YAML.")
    parser.add_argument("--budget", type=float, default=60.0, help="Search budget in seconds.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed.")
    parser.add_argument("--candidates", type=int, default=12, help="Initial candidate count.")
    parser.add_argument("--growth-factor", type=float, default=2.0, help="Fidelity growth factor (eta).")
    parser.add_argument("--strategy", default="knee_point", choices=["knee_point", "best_quality", "lowest_cost"], help="Pareto selection strategy.")
    parser.add_argument("--estimators", nargs="+", default=None, help="List of candidate estimators.")
    parser.add_argument("--min-roc-auc", type=float, default=0.70, help="Operational quality constraint.")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")

    constraints = {}
    if args.min_roc_auc is not None:
        constraints["min_roc_auc"] = args.min_roc_auc

    result = run_multifidelity_experiment(
        config_input=args.config,
        repo_root=REPO_ROOT,
        budget_seconds=args.budget,
        seed=args.seed,
        n_initial_candidates=args.candidates,
        growth_factor=args.growth_factor,
        selection_strategy=args.strategy,
        estimator_list=args.estimators,
        constraints=constraints,
    )

    summary = result["summary"]
    metrics = result["metrics"]
    opt_thresh_test = metrics.get("test_metrics_optimal_threshold", {})

    print("\n" + "=" * 68)
    print("O3 MULTI-FIDELITY OPTIMIZATION & SELECTION COMPLETED")
    print("=" * 68)
    print(f"  Experiment ID            : {summary['experiment_id']}")
    print(f"  Selected Model Family    : {summary['model']}")
    print(f"  Selection Strategy       : {args.strategy}")
    print(f"  Total Evaluations        : {summary['number_of_trials']}")
    print(f"  Search Budget            : {summary['budget']}s")
    print(f"  Actual Runtime           : {summary['runtime']}s")
    print(f"  Test ROC-AUC             : {summary['test_roc_auc']}")
    print(f"  Test Accuracy            : {summary['test_accuracy']}")
    print(f"  Default Recall (th=0.50) : {summary['test_recall']}")
    print(f"  Optimal Recall (th={metrics['explainability']['decision_threshold_analysis']['optimal_threshold']}): {opt_thresh_test.get('recall')} (F1: {opt_thresh_test.get('f1')})")
    print(f"  Energy Proxy (est.)      : {summary['energy_proxy_joules']} Joules")
    print(f"  Carbon Proxy (est.)      : {summary['carbon_proxy_grams']} g CO2")
    print("=" * 68 + "\n")


if __name__ == "__main__":
    main()
