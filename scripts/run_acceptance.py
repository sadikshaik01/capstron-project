"""Run the compact repeated-seed acceptance campaign."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.experiments.acceptance import run_acceptance_campaign


def main() -> None:
    parser = argparse.ArgumentParser(description="Run O2/O3 acceptance evidence collection.")
    parser.add_argument("--seeds", nargs="+", type=int, default=[41, 42, 43])
    parser.add_argument("--budget", type=float, default=30.0)
    parser.add_argument("--candidates", type=int, default=4)
    parser.add_argument("--skip-ablations", action="store_true")
    args = parser.parse_args()
    result = run_acceptance_campaign(
        repo_root=REPO_ROOT,
        seeds=args.seeds,
        budget_seconds=args.budget,
        n_initial_candidates=args.candidates,
        run_ablations=not args.skip_ablations,
    )
    print(json.dumps({"output_path": result["output_path"], "comparable_pairs": sum(p["status"] == "comparable" for p in result["pairs"])}, indent=2))


if __name__ == "__main__":
    main()
