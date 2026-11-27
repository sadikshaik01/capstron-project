# Final Validation Report

## Scope of this correction

The correction repaired the acceptance-engine logic, evidence labelling,
resource-boundary accounting, O3 `n_jobs` consistency, API validation, and
dashboard truthfulness. It did **not** delete historical datasets, models,
experiment artifacts, reports, or the legacy database.

## Current validated capabilities

- Bank Marketing schema validation, deterministic split, training-only
  preprocessing, and exclusion of `duration`.
- FLAML O2 and custom O3 Successive Halving workflows.
- O3 full-fidelity-only candidate selection and constrained Pareto abstention.
- Persisted manifests with dataset digest, split manifest, evidence class,
  resource boundary, resolved configuration, and proxy-energy accounting for
  new runs.
- Prediction input validation, API error handling, dashboard live-data binding,
  and explicit non-PASS acceptance reporting.

## Scientific limitation

The historical fixed test partition has been reused. Existing artifacts are
exploratory, not independent final acceptance evidence. Consequently the
current acceptance result is **NON-PASS** until the locked-partition protocol
is executed with fresh valid evidence. This is a methodological limitation,
not an implementation failure hidden by a test count.

## Resource and carbon statement

The system records direct CPU/RAM/runtime telemetry where available. Energy and
carbon on this Windows environment are TDP/CPU-utilisation proxy estimates;
they are not physical electricity or carbon measurements. New O2/O3 runs use
the same named `search_fit_only_v1` accounting boundary, but historical records
cannot be retroactively made comparable.

## Verification commands

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe scripts\run_acceptance.py --output results\acceptance\acceptance_report_current.json
.\.venv\Scripts\python.exe scripts\run_dashboard.py
```

Inspect the report JSON rather than relying on dashboard appearance or an old
static report.
