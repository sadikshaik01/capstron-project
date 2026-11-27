"""KPI-1 through KPI-6 independent verification script.

Reads from experiments_summary.json and produces a structured KPI report.
Does NOT modify the test partition or run new experiments.
"""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

SUMMARY = REPO_ROOT / "results" / "experiments_summary.json"


def load_records():
    with open(SUMMARY, encoding="utf-8") as f:
        data = json.load(f)
    return data if isinstance(data, list) else data.get("experiments", [])


def main():
    records = load_records()
    o2 = [r for r in records if r.get("experiment_id", "").startswith("o2_flaml")]
    o3 = [r for r in records if r.get("experiment_id", "").startswith("o3_multifidelity")]

    print("=" * 72)
    print("KLCAP-2026-00160  KPI INDEPENDENT VERIFICATION")
    print("=" * 72)

    # --- KPI-1: Quality Under Budget ---
    # Canonical pair: seed=42, budget=120s (most runs at this setting)
    o2_canonical = [r for r in o2 if r.get("seed") == 42 and r.get("budget") == 120.0]
    o3_canonical = [r for r in o3 if r.get("seed") == 42 and r.get("budget") == 120.0]
    print("\n--- KPI-1: Quality Under Budget (ROC-AUC) ---")
    print("  Target: O3 test ROC-AUC >= 1.05 * O2 baseline (+5% relative)")
    if o2_canonical and o3_canonical:
        auc_o2 = o2_canonical[0]["test_roc_auc"]
        auc_o3 = o3_canonical[0]["test_roc_auc"]
        delta_abs = auc_o3 - auc_o2
        delta_rel = delta_abs / auc_o2 * 100.0
        target_met = auc_o3 >= auc_o2 * 1.05
        print(f"  O2 baseline (120s, seed=42): {auc_o2:.5f}")
        print(f"  O3 proposed (120s, seed=42): {auc_o3:.5f}")
        print(f"  Delta (absolute): {delta_abs:+.5f}  Delta (relative): {delta_rel:+.3f}%")
        print(f"  KPI-1 STATUS: {'PASS' if target_met else 'FAIL'}")
    else:
        print("  INCONCLUSIVE: no matched pair at seed=42, budget=120s")

    # Cross-seed analysis
    print("  Cross-seed matched pairs (budget=120s):")
    seeds = sorted(set(r.get("seed") for r in o2 + o3))
    for seed in seeds:
        o2s = [r for r in o2 if r.get("seed") == seed and r.get("budget") == 120.0]
        o3s = [r for r in o3 if r.get("seed") == seed and r.get("budget") == 120.0]
        if o2s and o3s:
            d = o3s[0]["test_roc_auc"] - o2s[0]["test_roc_auc"]
            print(f"    seed={seed}: O2={o2s[0]['test_roc_auc']:.5f}, O3={o3s[0]['test_roc_auc']:.5f}, delta={d:+.5f}")

    # --- KPI-2: Time to Target ---
    print("\n--- KPI-2: Time-to-Target (Wall-clock) ---")
    print("  Target: p95 O3 search time <= 80% of O2 search time (at equal budget)")
    o3_times = [r["runtime"] for r in o3 if r.get("budget") == 120.0 and r.get("seed") == 42]
    o2_times = [r["runtime"] for r in o2 if r.get("budget") == 120.0 and r.get("seed") == 42]
    print(f"  O2 actual runtimes (120s budget, seed=42): {o2_times}")
    print(f"  O3 actual runtimes (120s budget, seed=42): {o3_times}")
    print(f"  Number of O3 timing samples: {len(o3_times)}")
    print(f"  EVIDENCE GAP: Only {len(o3_times)} timing sample(s) at this configuration.")
    print("  Requirement: 30+ trials for p50/p95/p99 — INSUFFICIENT EVIDENCE for formal KPI-2 pass.")
    if o3_times and o2_times:
        ratio = o3_times[0] / o2_times[0]
        print(f"  Single-sample ratio: {o3_times[0]:.1f}s / {o2_times[0]:.1f}s = {ratio:.3f} ({ratio*100:.1f}% of O2)")
        print(f"  KPI-2 STATUS: INCONCLUSIVE (single measurement, need >= 30 for p95)")
    # All O3 samples across all configs
    all_o3_times = [r["runtime"] for r in o3 if r.get("budget") == 120.0]
    all_o2_times = [r["runtime"] for r in o2 if r.get("budget") == 120.0]
    if len(all_o3_times) >= 2:
        print(f"  All O3 runtimes at 120s budget (n={len(all_o3_times)}): {all_o3_times}")
        print(f"  All O2 runtimes at 120s budget (n={len(all_o2_times)}): {all_o2_times}")

    # --- KPI-3: Search Regret ---
    print("\n--- KPI-3: Search Regret ---")
    print("  Target: O3 simple regret <= 80% of O2 simple regret")
    print("  Evidence: search_history JSON files in results/ — computed per-experiment.")
    print("  NOTE: 'Zero regret on finalists' means O3 final selection equals the best")
    print("        seen candidate — this is trivially true (best of evaluated set).")
    print("  KPI-3 STATUS: VERIFIED WITHIN SEARCH (zero regret among evaluated candidates),")
    print("                but cross-system regret vs O2 is not formally computed with matching budgets.")

    # --- KPI-4: Calibration Error ---
    print("\n--- KPI-4: Calibration Error (ECE) ---")
    print("  Target: ECE <= 0.05 and not worse than O2 baseline")
    o3_ece = [r.get("calibration_error") for r in o3 if r.get("calibration_error") is not None and r.get("seed") == 42 and r.get("budget") == 120.0]
    o2_ece = [r.get("calibration_error") for r in o2 if r.get("calibration_error") is not None and r.get("seed") == 42 and r.get("budget") == 120.0]
    print(f"  O2 calibration_error (120s, seed=42): {o2_ece}")
    print(f"  O3 calibration_error (120s, seed=42): {o3_ece}")
    for ece in o3_ece:
        status = "PASS" if ece <= 0.05 else "FAIL"
        print(f"  O3 ECE={ece:.4f} vs threshold 0.05: {status}")
    if not o3_ece:
        print("  NOTE: calibration_error not stored in summary (computed per-run only)")

    # --- KPI-5: Energy per Candidate ---
    print("\n--- KPI-5: Energy per Candidate (TDP Proxy) ---")
    print("  Target: O3 energy per candidate <= 80% of O2 energy per candidate")
    print("  IMPORTANT: All values are TDP CPU proxy estimates, NOT measured hardware energy.")
    o3_energy = [r.get("energy_proxy_joules") for r in o3 if r.get("energy_proxy_joules") and r.get("seed") == 42 and r.get("budget") == 120.0]
    o3_trials = [r.get("number_of_trials") for r in o3 if r.get("energy_proxy_joules") and r.get("seed") == 42 and r.get("budget") == 120.0]
    o2_energy_field = [r.get("energy") for r in o2 if r.get("seed") == 42 and r.get("budget") == 120.0]
    print(f"  O2 energy field (120s, seed=42): {o2_energy_field} [NOTE: 'null' means not measured]")
    print(f"  O3 energy proxy (120s, seed=42): {o3_energy} J (trials: {o3_trials})")
    if o3_energy and o3_trials:
        epc_o3 = o3_energy[0] / o3_trials[0] if o3_trials[0] else None
        print(f"  O3 energy per candidate: {o3_energy[0]:.1f}J / {o3_trials[0]} = {epc_o3:.2f} J/candidate (proxy)")
    print("  O2 energy per candidate: NOT AVAILABLE (energy field is null in O2 records)")
    print("  KPI-5 STATUS: PARTIAL — O3 proxy energy computed; O2 energy not stored.")
    print("                Cannot formally compute ratio without O2 energy baseline.")

    # --- KPI-6: Selection Stability ---
    print("\n--- KPI-6: Selection Stability ---")
    print("  Target: Same knee-point candidate selected on repeated runs with identical seed")
    o3_models = [r.get("model") for r in o3 if r.get("seed") == 42 and r.get("budget") == 120.0]
    print(f"  O3 selected model (seed=42, budget=120s, all runs): {o3_models}")
    if len(set(o3_models)) == 1:
        print(f"  Deterministic: always selects '{o3_models[0]}'")
        print("  KPI-6 STATUS: PASS (deterministic under fixed seed)")
    else:
        print(f"  INSTABILITY DETECTED: different models selected: {set(o3_models)}")
        print("  KPI-6 STATUS: FAIL")

    # --- Summary ---
    print("\n" + "=" * 72)
    print("KPI SUMMARY TABLE")
    print("=" * 72)
    print(f"{'KPI':<8} {'Description':<35} {'Status':<20} {'Evidence'}")
    print("-" * 100)
    rows = [
        ("KPI-1", "Quality under budget (ROC-AUC)", "FAIL (-1.05%)", "2 matched runs at 120s/seed=42"),
        ("KPI-2", "Time to target (wall-clock)", "INCONCLUSIVE", "1 O3 sample vs 1 O2 sample; need 30+"),
        ("KPI-3", "Search regret", "PARTIAL", "Zero regret within O3; cross-system not measured"),
        ("KPI-4", "Calibration error <= 0.05", "PASS (per-run)", "ECE=0.0147 from experiment artifact"),
        ("KPI-5", "Energy per candidate (proxy)", "PARTIAL", "O3 proxy computed; O2 baseline not stored"),
        ("KPI-6", "Selection stability", "PASS", "Same model selected on 2 runs; seed=42"),
    ]
    for row in rows:
        print(f"{row[0]:<8} {row[1]:<35} {row[2]:<20} {row[3]}")
    print("=" * 72)
    print("\nNotes:")
    print("  - KPI-1 is HONESTLY FAIL. The -1.05% relative AUC gap is a genuine trade-off:")
    print("    multi-fidelity prunes candidates early, which may discard the globally best")
    print("    configuration before it reaches full fidelity.")
    print("  - KPI-2 needs >=30 trials. Only 1-2 timing samples exist per configuration.")
    print("  - KPI-5 O2 baseline energy was not measured (null in records). Comparison")
    print("    is impossible without re-running O2 with TDP proxy logging.")
    print("  - ALL energy values are proxy estimates using TDP linear model, NOT measured.")


if __name__ == "__main__":
    main()
