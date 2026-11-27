# KPI Acceptance Report

## Current decision

**Overall acceptance: NON-PASS.** The generated report at
`results/acceptance/acceptance_report_current.json` is the current authority.
It is intentionally separate from the preserved historical report
`results/acceptance/acceptance_report.json`.

The repository contains historical O2/O3 artifacts, but the canonical test
partition was evaluated repeatedly before this correction. Those artifacts are
therefore exploratory and cannot demonstrate independent final acceptance.

| KPI | University target | Current status | Reason |
|---|---|---|---|
| KPI-1 quality under budget | O3 ≥ 5% relative O2 improvement, or approved threshold | INVALID | Historical records lack a complete frozen equal-envelope comparison and an independent acceptance partition. |
| KPI-2 time to target | p95 ≤ 0.80 × O2; ≥30 trials/condition | INVALID | No valid paired repeated acceptance trials are available. |
| KPI-3 search regret | ≤ 0.80 × O2; no critical condition worse | INVALID | No pre-declared cross-method regret oracle is persisted. Within-search hindsight regret is not the KPI. |
| KPI-4 calibration | ECE ≤ 0.05 and no worse than O2 | INVALID | Historical values are not independent matched acceptance evidence. |
| KPI-5 energy/candidate | ≤ 0.80 × O2, no critical quality regression | INVALID | Historical O2 lacks comparable structured proxy accounting; legacy O3 values are estimates. |
| KPI-6 selection stability | O2 +3pp, or within 1pp with ≥20% resource gain | INVALID | No valid repeated independent paired evidence exists. |

## What the implementation now enforces

- KPI values and statuses are computed from persisted records; none are
  hard-coded as PASS.
- A comparison must declare matching dataset, split digest, seed, budget,
  parallelism, estimator space, and resource boundary.
- Acceptance runs require an external lock file with matching dataset and split
  digests. Normal runs default to `evaluation.mode: exploratory`.
- KPI-2 cannot pass before 30 valid matched trials per condition.
- Energy comparisons require the same declared method and resource boundary.
  TDP values remain estimates, not direct electricity measurements.
- A non-PASS mandatory KPI, AC, or negative test makes `all_passed` false.

## Re-run the report

```powershell
.\.venv\Scripts\python.exe scripts\run_acceptance.py --output results\acceptance\acceptance_report_current.json
```

The command exits with code `1` while acceptance is non-PASS. This is expected
and should not be bypassed.

## Path to a valid acceptance result

1. Obtain an assessor-controlled or newly independent acceptance partition.
2. Create a reviewed lock JSON containing the partition ID, purpose,
   dataset digest, split digest, and issuing authority.
3. Configure both O2 and O3 with exactly the same frozen data/resource
   envelope and `evaluation.mode: acceptance`.
4. Collect the required repeated trials, including ≥30 timing trials per
   condition, using the same telemetry method and boundary.
5. Run the acceptance harness; retain raw artifacts, manifests, logs, and this
   generated report.
