# Current-State Audit

**Audit date:** 2026-11-10  
**Contract:** `CODEX_CAPSTONE_MASTER_HANDOFF.md` supplied by the student  
**Scope:** repository state before repair work. Claims below are based on direct inspection or commands recorded here; existing documentation and historical result files are not treated as verified evidence unless reproduced.

## Starting condition

The repository is a Python 3.12 CLI application, not a web/API application. Its main implementation is in `src/data`, `src/optimization`, `src/experiments`, and `src/metrics`; CLI runners are `scripts/run_baseline.py`, `scripts/run_multifidelity.py`, and `scripts/predict_customer.py`. It uses YAML configuration, pytest, FLAML, scikit-learn, pandas, matplotlib, psutil, and joblib.

The worktree was already dirty before this audit. It includes modified presentation files, documentation, result summaries, source and test changes, plus an untracked `README.md`. These are preserved. No reset, checkout, deletion, or replacement was performed.

## Commands and observed results

| Command | Observed result |
|---|---|
| `git status --short --branch` | `main` with substantial pre-existing staged, modified, and untracked work. |
| `& .\\.venv\\Scripts\\python.exe -m pytest -q` | **102 passed** in 82.26 s (Python 3.12.14). This is a current-suite result, not proof that all official requirements are met. |
| `& .\\.venv\\Scripts\\python.exe scripts\\run_baseline.py --config configs\\baseline.yaml --verbose 0` | **FAIL**: FLAML/joblib parallel memmap attempt failed in the sandbox (`FileNotFoundError` followed by `_pickle.PicklingError`). The configuration's `n_jobs: -1` is reproducibly incompatible here. |
| `& .\\.venv\\Scripts\\python.exe scripts\\run_multifidelity.py --config configs\\multifidelity.yaml --budget 60 --seed 42` | Process exit 0, but three `lrl2` candidates and permutation importance failed with `Could not pickle the task to send it to the workers`; joblib emitted leaked-resource warnings. It wrote experiment `o3_multifidelity_20261110T134345Z_a64547e5`: 19 evaluations, 40.139 s, test ROC-AUC 0.79599. This run is **incomplete/degraded**, not acceptance evidence. |
| `pip check` | No dependency-conflict output. |

## Dataset actually found

The primary configured input is `bank/bank-full.csv`: semicolon-delimited, 45,211 rows and 17 columns. Its SHA-256 is `d1513ec63b385506f7cfce9f2c5caa9fe99e7ba4e8c3fa264b3aaf0f849ed32d`. Target `y` has `no=39,922` and `yes=5,289`; there are no missing values or duplicate rows. Seed 42 yields disjoint 28,934 / 7,234 / 9,043 train/validation/test partitions. Training-only preprocessing removes `duration` and yields 50 encoded features.

The repository also contains `bank-additional`, but current configs use only the required primary Bank Marketing file. `bank/bank-names.txt` is the local provenance source; it requests citation but does not provide a formal licence, source URL, access date, or custodian. The documentation incorrectly assigns `poutcome=nonexistent` to the primary base file; its real category is `other`.

## What exists and works

| Area | Located implementation | Verified state |
|---|---|---|
| Local CSV loading and generic schema inspection | `src/data/loader.py`, `src/data/validator.py` | Unit tests pass; real base data validates. |
| Stratified 64/16/20 splitting and train-only preprocessing | `src/data/splitter.py`, `src/data/preprocessing.py` | Unit tests pass; real split is disjoint and excludes `duration`. |
| O2 reference implementation | `src/experiments/baseline.py` | Code and artifacts exist, but default real CLI is currently broken by parallelism. |
| O3 successive-halving implementation | `src/optimization/successive_halving.py`, `src/experiments/multifidelity_experiment.py` | Runs in degraded form; genuine rungs/pruning are present but selection/evidence defects are material. |
| Metrics, ECE, telemetry, artifacts, inference CLI | `src/metrics/*`, `src/experiments/telemetry.py`, `src/experiments/artifacts.py`, `scripts/predict_customer.py` | Tests pass; real O3 run exposed parallel explainability failure. |

## Gaps, defects, and risks

1. **Official PDF unavailable in the repository.** The handoff transcribes core requirements, but exact PDF-only comparison is blocked until the student copies `KLCAP-2026-00160_Budget-Aware_AutoML_Orchestrator_with_Multi-Fidelity_Search_and_Carbon-Normalised_M.pdf` into `docs/` or the root.
2. **No end-to-end generic dataset registry/metadata adapter.** Both runners hard-code `validate_bank_marketing_dataset`; a new valid target/schema cannot run without changing engine code. Config schema/provenance fields are largely unwired.
3. **Baseline is not operable in the current environment.** Default `n_jobs=-1` causes the real FLAML command to fail. Test coverage masks it by using `n_jobs=1`.
4. **O3 is not safely comparable or fully deterministic.** It ranks candidates at their highest *achieved* fidelity, allowing pruned partial-fidelity models to compete with full-fidelity finalists. Tie-breaking uses Python `hash()`, which varies between processes. It can select an infeasible model after constraints reject every candidate.
5. **Resource/energy comparison is inconsistent.** O2 measures whole-search telemetry while O3 attaches a per-candidate proxy; O3 hard-codes a 475 gCO2/kWh intensity with no source, region, or timestamp. This cannot support a carbon KPI claim.
6. **Missing required evidence and acceptance harness.** No partition fingerprint/manifest, dataset provenance manifest, code revision linkage, controlled baseline-vs-O3 comparison, confidence intervals, stability runs, condition slices, ablation, or all six explicitly recorded negative-test campaigns exist.
7. **Explainability lacks local explanations** and currently attempts parallel permutation importance, which fails here. Its fallback is truthful but produces no useful explanation.
8. **Documentation overclaims.** Existing reports say 100% complete/verified and present historical results as settled. The new experiment has not verified these claims; the observed O3 run does not meet a 5% relative quality improvement over the historical 60-second O2 result.
9. **Operational/system requirements are incomplete.** There is no API/UI (a documented CLI can satisfy the interface minimum), no explicit safe degraded-mode contract, no structured failure catalogue with recovery evidence, and no security/path policy covering configured datasets.

## Recommended repair order

1. Repair safe configuration, local-path validation, reproducibility manifests, generic dataset registry, and the parallelism failure.
2. Correct O3 promotion/finalist selection, hard-constraint abstention, deterministic ordering, telemetry/energy semantics, and optional-dependency behaviour.
3. Add an experiment-comparison/acceptance harness, uncertainty/stability/slice/ablation evidence, and NT-1 through NT-6 tests.
4. Run controlled O2/O3 experiments under an explicitly frozen equal envelope; generate evidence only from those runs.
5. Correct docs, data/model cards, protocol, and README to report PASS/FAIL/NOT RUN/BLOCKED honestly.
