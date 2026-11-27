# Requirement-to-Code Traceability

> **Correction notice (2026-11-28):** This legacy table predates the
> evidence-gated correction. Read `PROJECT_CORRECTION_MASTER_PLAN.md`,
> `EVIDENCE_MANIFEST.md`, and `KPI_ACCEPTANCE_REPORT.md` for the current
> status. In particular, historical artifacts are exploratory, and final
> acceptance is currently NON-PASS pending a locked independent protocol.

Status is evidence-based as of the initial audit. **IMPLEMENTED** means code was located, not that the requirement has passed acceptance.

| Contract requirement | Located code / test | Current status | Evidence or gap |
|---|---|---|---|
| O1 problem/contract, risks, stakeholder validation | Existing docs only | PARTIAL | No charter, source-to-claim map, ADR, or signed/versioned stakeholder validation. |
| FR-1 configurable ingestion and provenance | `src/data/{loader,validator}.py` | PARTIAL | Local loading/validation works; no registry/metadata/provenance manifest. |
| Leakage-safe 64/16/20 splits | `src/data/splitter.py`; `tests/test_split.py` | PASS (unit) | Real source data split verified; partition fingerprint absent. |
| Training-only preprocessing | `src/data/preprocessing.py`; `tests/test_preprocessing.py` | PASS (unit) | Generic categorical config is not wired; `duration` is excluded. |
| O2 FLAML baseline | `src/experiments/baseline.py`; `tests/test_baseline.py` | FAIL (system) | Default real command fails with configured `n_jobs=-1`. |
| O2 independent oracle / failure catalogue | None complete | MISSING | Search history is not an independent oracle; no formal catalogue evidence. |
| O3 multi-fidelity, promotion, early stop | `src/optimization/successive_halving.py`; `tests/test_multifidelity.py` | PARTIAL | Rungs/pruning exist; partial-fidelity finalist selection invalidates final comparison. |
| Budget/resource-aware candidates | O3 controller / telemetry | PARTIAL | Checks occur between trials; no per-trial timeout and comparison telemetry differs from O2. |
| Constrained Pareto selection | `src/optimization/pareto.py` | FAIL (contract) | Empty feasible set falls back to an infeasible model in runner. |
| Calibration | `src/metrics/calibration.py` | PASS (unit), NOT RUN (acceptance) | ECE is fixed-bin; no controlled KPI comparison yet. |
| Explainability: global and local | `src/experiments/explainability.py` | PARTIAL | Permutation global code exists; local explanation missing and real parallel importance failed. |
| Energy/carbon audit | telemetry + `pareto.py` | FAIL (evidence) | Direct energy truthfully unsupported; proxy carbon intensity is unsourced. |
| O2/O3 fair comparison / KPIs | Historical result docs | NOT RUN | No frozen equal-envelope acceptance harness or repeated 30-trial evidence. |
| Stability, uncertainty, slices, ablation | Metric helpers only | MISSING | No integrated repeated runs, CIs, available-condition report, or ablation. |
| O4 integrated CLI, safe failure/recovery | runners + inference CLI | PARTIAL | CLI exists; no formal degraded-mode/recovery evidence and current default baseline fails. |
| NT-1 through NT-6 | `tests/test_failures_and_boundaries.py` | PARTIAL | Five generic tests; not six named campaigns with required records. |
| D1–D7 deliverables | mixed docs/artifacts | PARTIAL / BLOCKED | Audit/traceability now added; PDF and stakeholder evidence are unavailable; final report/poster/video/viva not verified. |

The exact official-PDF mapping remains **BLOCKED** because the PDF is not in the repository. This table maps the complete handoff transcription and will be updated with test/evidence paths after repairs.
