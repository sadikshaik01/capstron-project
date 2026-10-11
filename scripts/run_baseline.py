#!/usr/bin/env python3
"""Convenient CLI runner for the O2 reference AutoML baseline experiments."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

# Ensure repository root is on sys.path
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.experiments.baseline import run_baseline_experiment


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run reproducible O2 AutoML baseline experiments on Bank Marketing."
    )
    parser.add_argument(
        "--config",
        default="configs/baseline.yaml",
        help="Path to YAML configuration file (default: configs/baseline.yaml).",
    )
    parser.add_argument(
        "--budget",
        type=float,
        default=None,
        help="Search budget in seconds (overrides config).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Random seed (overrides config).",
    )
    parser.add_argument(
        "--estimators",
        nargs="+",
        default=None,
        help="List of model estimators to evaluate (e.g. lrl1 lrl2 rf extra_tree lgbm).",
    )
    parser.add_argument(
        "--verbose",
        type=int,
        default=1,
        help="FLAML verbosity level (default: 1).",
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    result = run_baseline_experiment(
        config_input=args.config,
        repo_root=REPO_ROOT,
        budget_seconds=args.budget,
        seed=args.seed,
        estimator_list=args.estimators,
        verbose=args.verbose,
    )

    summary = result["summary"]
    print("\n" + "=" * 65)
    print("O2 BASELINE EXPERIMENT RUN COMPLETED")
    print("=" * 65)
    print(f"  Experiment ID     : {summary['experiment_id']}")
    print(f"  Selected Model    : {summary['model']}")
    print(f"  Search Budget     : {summary['budget']}s")
    print(f"  Actual Runtime    : {summary['runtime']}s")
    print(f"  Number of Trials  : {summary['number_of_trials']}")
    print(f"  Validation Score  : {summary['validation_score']} (ROC-AUC)")
    print(f"  Test ROC-AUC      : {summary['test_roc_auc']}")
    print(f"  Test Accuracy     : {summary['test_accuracy']}")
    print(f"  Test F1           : {summary['test_f1']}")
    print(f"  Calibration (ECE) : {summary['calibration_error']}")
    print(f"  Mean CPU Usage    : {summary['cpu_usage']}%")
    print(f"  Peak RAM (RSS)    : {summary['memory_usage']} MB")
    print(f"  Energy Consumed   : {summary['energy']} (Hardware unmeasured)")
    print("=" * 65 + "\n")


if __name__ == "__main__":
    main()
