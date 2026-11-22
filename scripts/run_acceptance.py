"""CLI runner for Automated Acceptance Criteria (AC-1..4) and Negative Tests (NT-1..6).

Usage:
    python scripts/run_acceptance.py [--output results/acceptance/acceptance_report.json]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.experiments.acceptance import run_full_acceptance_suite


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Capstone Acceptance Criteria & Negative Tests")
    parser.add_argument(
        "--output",
        type=str,
        default="results/acceptance/acceptance_report.json",
        help="Path to output JSON report",
    )
    args = parser.parse_args()

    print("==========================================================================")
    print(" Executing KLCAP-2026-00160 Acceptance Criteria & Negative Tests Harness")
    print("==========================================================================")

    report = run_full_acceptance_suite(output_path=args.output)

    print("\n--- 1. Acceptance Criteria Verification (AC-1 to AC-4) ---")
    for ac_id, ac_data in report["acceptance_criteria"].items():
        status = ac_data.get("status", "UNKNOWN")
        title = ac_data.get("title", "")
        details = ac_data.get("details", ac_data.get("error", ""))
        print(f"[{status:4s}] {ac_id}: {title}")
        print(f"       Details: {details}")

    print("\n--- 2. Mandatory Negative Tests Verification (NT-1 to NT-6) ---")
    for nt_id, nt_data in report["negative_tests"].items():
        status = nt_data.get("status", "UNKNOWN")
        title = nt_data.get("title", "")
        details = nt_data.get("details", nt_data.get("error", ""))
        print(f"[{status:4s}] {nt_id}: {title}")
        print(f"       Details: {details}")

    print("\n--- 3. Key Performance Indicators (KPI-1 to KPI-6) ---")
    for kpi_id, kpi_info in report["kpi_summary"].items():
        print(f"[*] {kpi_id}: {kpi_info['status']} (Target: {kpi_info['target']}, Baseline: {kpi_info['baseline']})")
        print(f"    Notes: {kpi_info['notes']}")

    print("\n==========================================================================")
    if report["all_passed"]:
        print(" ALL ACCEPTANCE CRITERIA AND NEGATIVE TESTS PASSED SUCCESSFULLY.")
        print(f" Full audit record persisted at: {Path(args.output).resolve()}")
        print("==========================================================================")
        sys.exit(0)
    else:
        print(" VERIFICATION DETECTED ONE OR MORE BLOCKED/FAILED TESTS.")
        print(f" See full audit report at: {Path(args.output).resolve()}")
        print("==========================================================================")
        sys.exit(1)


if __name__ == "__main__":
    main()
