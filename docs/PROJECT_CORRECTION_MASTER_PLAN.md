# Project Correction Master Plan — KLCAP-2026-00160

**Project:** Budget-Aware AutoML Orchestrator with Multi-Fidelity Search and Carbon-Normalised Model Selection  
**Correction branch:** `codex/klcap-2026-00160-correction`  
**Audit snapshot:** 2026-11-27  
**Status vocabulary:** PASS, FAIL, INCONCLUSIVE, INVALID, BLOCKED, NOT IMPLEMENTED.

## Purpose and preservation rules

This plan corrects the implementation without deleting, rewriting, or presenting
historical experiments as fresh evidence. Existing records under `results/`, model
artifacts, predictions, reports, and the dataset are retained. Historical result
files are exploratory evidence unless their provenance, split identity, resource
envelope, and independence can be demonstrated. A successful unit-test run is not
by itself an acceptance result.

The repository was inspected before code correction. Work is isolated on the
correction branch named above. No destructive database migration, reset, branch
deletion, or replacement of historical data is in scope.

## Phase 0 audit summary

| Area | Evidence observed | Correction consequence |
|---|---|---|
| Data preparation | `bank/bank-full.csv` has 45,211 rows; deterministic seed 42 creates disjoint 28,934 / 7,234 / 9,043 train/validation/test partitions; `duration` is excluded and preprocessing is fit on training data. | Preserve this pipeline; add an immutable partition/evidence manifest for future acceptance work. |
| Test independence | Baseline and O3 runners evaluate the same deterministic test partition and historical prediction artifacts show repeated test evaluation. | The local test partition is no longer an untouched final acceptance partition. Historical results must not support AC-3 or independent KPI claims. |
| O2/O3 comparison | O2/O3 history uses mixed budgets and seeds; O2 energy values are missing while O3 has a TDP proxy; there are fewer than 30 comparable trials per condition. | KPI-2 and KPI-5 cannot be PASS; KPI claims require comparable, repeated, stored evidence. |
| Acceptance engine | The previous harness contained literal KPI values/statuses and initialized `all_passed` to true; a historical report could show KPI-1 FAIL while `all_passed` remained true. | Replace it with evidence-driven calculations and conservative overall status logic. |
| O3 envelope | The selected O3 model was refit with `n_jobs=-1` despite a configured worker limit; runtime accounting excluded post-search work. | Preserve the configured worker envelope and explicitly record measurement boundaries. |
| API/dashboard | Fallback overview/dataset values and dashboard claims were literal values; validation errors could become 500 responses. | Return stored/validated evidence only, add input errors and truthful empty states. |
| Energy/carbon | Direct energy telemetry is unavailable on this platform; O3 can calculate a declared CPU-TDP proxy. | Label proxies as estimates; never call them measured electricity or measured carbon. |

The existing full pytest suite was reported as passing during the audit, but its
acceptance tests asserted the flawed hard-coded PASS behaviour. That result is
implementation-regression evidence only, not proof of university acceptance.

## File-level implementation checklist

| Area | Primary files | Required outcome | Phase |
|---|---|---|---|
| Data identity and provenance | `src/data/{loader,splitter,registry}.py`, `configs/*.yaml`, `docs/DATA_CARD.md`, `docs/EVIDENCE_MANIFEST.md` | Dataset digest, split fingerprint, provenance fields, and an explicit historical/acceptance label. | 1 |
| O2/O3 frozen comparison | `src/experiments/{baseline,multifidelity_experiment,config}.py`, `src/optimization/{successive_halving,pareto}.py` | Same declared envelope, actual runtime configuration in manifests, complete O3 cost boundary, reproducible finalist rules. | 2 |
| KPI and acceptance | `src/experiments/acceptance.py`, `src/metrics/*`, `tests/test_acceptance_and_negative.py` | Stored-evidence calculations, PASS/FAIL/INCONCLUSIVE/INVALID statuses, and no aggregate PASS with a mandatory non-PASS result. | 3 |
| Resource semantics | `src/experiments/telemetry.py`, `src/optimization/pareto.py`, runners | Monotonic duration, direct-versus-estimate metadata, comparable candidate boundary, explicit missing telemetry. | 4 |
| Recovery and negative campaigns | API, runners, validator, database, tests | NT-1–NT-6 fixtures with trigger, observed outcome, degraded response, recovery, and residual-risk records. | 5 |
| O4 integration | `src/api/server.py`, `src/db/database.py`, `src/web/index.html`, API tests | Validated API contracts, live data only, no synthetic KPI/chart claims, useful empty/error/degraded states. | 6 |
| Verification and handoff | `tests/`, `scripts/`, `docs/` | Re-run unit/integration suite, preserve reports, provide honest acceptance and reproduction report. | 7 |

## Phase gates

| Phase | Gate to continue | Current correction intent |
|---|---|---|
| 0 — protection/audit | Repository state known; historical artifacts protected; defects documented. | Complete for the code/doc audit; later changes must remain incremental. |
| 1 — data integrity | Dataset identity and splits documented; historical test use labelled; a new acceptance protocol defined. | In progress; a truly untouched acceptance partition remains unavailable locally. |
| 2 — O2/O3 comparison | Frozen config/envelope recorded and candidate/refit accounting consistent. | In progress. |
| 3 — acceptance engine | No hard-coded results; tests cover PASS, FAIL, INCONCLUSIVE, INVALID and aggregate logic. | In progress. |
| 4 — telemetry | Measurement method/boundary and missing data represented for both methods. | In progress. |
| 5 — reliability | Named negative tests detect, contain, recover from, and retain evidence of failures. | In progress. |
| 6 — integration | API/UI contracts tested against stored results and rendered without fabricated claims. | In progress. |
| 7 — final verification | Full suite and documented commands run; final report links each claim to evidence. | Pending completion of prior gates. |

## Risk and rollback plan

| Risk | Guardrail | Safe rollback/recovery |
|---|---|---|
| Loss of historical evidence | Do not delete or overwrite existing experiment IDs, artifacts, or rows. Write new reports/records under new IDs/paths. | Revert only correction-branch source/docs commits; retain historical `results/` evidence. |
| Test leakage persists | Mark current fixed test partition historical; block independent acceptance conclusions without a supplied locked partition or new data. | Keep development evaluation separate; request assessor-controlled data for a valid final run. |
| False KPI acceptance | Calculate from linked records and reject missing/incompatible evidence. | Emit `INCONCLUSIVE` or `INVALID`; do not substitute a default PASS. |
| Resource comparison changes behaviour | Record the configured and effective worker count, timing boundary, and measurement method. | Retain prior records as historical and create a new comparison record rather than editing them. |
| API/UI regression | Add contract tests before changing response semantics and show explicit empty/error states. | Restore compatible fields only when backed by actual records; do not restore fabricated fallback values. |
| Environment/hardware limitation | Treat unavailable direct energy telemetry or external assessor data as a documented blocker. | Keep proxy calculations labelled and leave hardware-dependent KPIs inconclusive. |

## Evidence policy

Only a record that identifies the dataset digest, immutable partition identity,
configuration, code revision, actual resource envelope, run IDs, measurement
boundary, and analysis method may be considered for acceptance. A result without
these links is exploratory. The detailed policy is in
[`EVIDENCE_MANIFEST.md`](EVIDENCE_MANIFEST.md) and
[`EXPERIMENT_PROTOCOL.md`](EXPERIMENT_PROTOCOL.md).

