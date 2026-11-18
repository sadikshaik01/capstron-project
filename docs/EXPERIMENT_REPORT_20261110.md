# Controlled Experiment Report — 2026-11-10

This report replaces no historical evidence. It records the new post-repair runs only.

## Frozen comparison envelope

- Dataset: bundled UCI Bank Marketing base file, SHA-256 `d1513ec63b385506f7cfce9f2c5caa9fe99e7ba4e8c3fa264b3aaf0f849ed32d`.
- Target: `y`; `duration` excluded; deterministic seed 42; 64/16/20 stratified train/validation/test partition.
- Candidate families: L1/L2 logistic regression, random forest, extra trees.
- Resource setting: serial `n_jobs=1`, same Windows host, sequential execution.
- O2: FLAML; O3: project-specific successive halving with 12 initial candidates and 12.5%/25%/50%/100% data fidelities.
- Nominal search budget: 120 seconds for each method.

## Actual results

| Measure | O2 FLAML | O3 multi-fidelity | Interpretation |
|---|---:|---:|---|
| Experiment ID | `o2_flaml_20261110T135526Z_31c450ee` | `o3_multifidelity_20261110T140247Z_0a6a38e4` | Evidence paths below. |
| Search runtime | 120.050 s | 28.777 s | O3 used 24.0% of O2 wall time. |
| Evaluations | 15 | 22 across four rungs | O3 pruned 6, then 3, then 2 candidates. |
| Selected family | RF | RF (`cand_001_rf`) | O3 selection is based only on a completed 100%-fidelity finalist. |
| Validation ROC-AUC | 0.80277 | 0.79833 | O3 lower by 0.00444. |
| Test ROC-AUC | 0.79878 | 0.79746 | O3 lower by 0.00132 (−0.165% relative). |
| Test ECE (10 uniform bins) | 0.00666 | 0.01474 | Both are ≤0.05; O3 is worse than O2. |
| Test F1 (default threshold) | 0.32867 | 0.33028 | Small O3 increase. |
| Test F1 (validation-tuned threshold) | not run in O2 runner | 0.48992 | Not a fair cross-method KPI because the baseline runner has not yet applied the same threshold protocol. |
| Direct hardware energy | unavailable | unavailable | Windows host exposed no supported direct counter. |
| Carbon estimate | unavailable | unavailable | No sourced region/timestamp intensity was configured. O3 stores only a clearly labelled 189.2178 J TDP/CPU proxy for the accepted path. |

## KPI status

| KPI | Official rule | Result | Status |
|---|---|---|---|
| KPI-1 quality under budget | ≥5% relative O2 improvement or approved domain threshold | −0.165% test ROC-AUC relative to O2 | **FAIL** |
| KPI-2 time to target | p95 ≤0.80× O2 at equal/better functional quality | O3 is faster but lower quality; no 30-run p95 | **FAIL** |
| KPI-3 search regret | ≤0.80× O2, no critical degradation | Existing regret uses each run's hindsight best, not a shared independent oracle | **NOT RUN** |
| KPI-4 calibration | ECE ≤0.05 and no worse than O2 | 0.01474 ≤0.05 but worse than 0.00666 | **FAIL** |
| KPI-5 energy | ≤0.80× O2 per accepted result | Direct energy unavailable; boundaries of current proxies differ | **NOT MEASURABLE** |
| KPI-6 stability | reference +3 points or equivalent resource improvement | No controlled repeated-seed campaign | **NOT RUN** |

## 60-second boundary result

After serial-safety repair, O2 completed a 60-second run (`o2_flaml_20261110T135240Z_d770391f`, test ROC-AUC 0.79091). O3 at 60 seconds reached only the second rung and **abstained**: no full-fidelity candidate was selected. This is expected safe degraded behaviour, not a successful comparison.

## Evidence

- O2 metrics: `results/metrics/o2_flaml_20261110T135526Z_31c450ee.json`
- O2 manifest: `results/metrics/o2_flaml_20261110T135526Z_31c450ee_manifest.json`
- O3 metrics: `results/metrics/o3_multifidelity_20261110T140247Z_0a6a38e4.json`
- O3 manifest: `results/metrics/o3_multifidelity_20261110T140247Z_0a6a38e4_manifest.json`
- Search histories and plots are linked by those manifests.

## Limitations

This is one run per method, not a 30-trial acceptance campaign. The O2/O3 methods have the same families and budget but different search policies, and serial execution changes earlier historical timing. No conclusion about generalisation beyond this Bank Marketing envelope is supported.
