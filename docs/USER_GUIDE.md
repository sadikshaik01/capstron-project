# User Guide

## Demonstration flow

1. Start the dashboard and confirm the health state and data source.
2. Visit **Dataset** to show validation, exclusion of `duration`, and the
   derived source digest.
3. Visit **Experiment Configuration** and explain that normal runs are
   exploratory because the historical partition is already known.
4. Run a small O2 or O3 job only when appropriate; confirm the resource prompt.
5. Show O3 rungs, pruning, Pareto rationale, telemetry label, and prediction
   input validation.
6. Run the acceptance harness and show its non-PASS result honestly.

## Interpreting labels

- `PASS`: target and required evidence are both satisfied.
- `FAIL`: valid evidence misses a target.
- `INCONCLUSIVE`: evidence/trial volume is insufficient.
- `INVALID`: protocol or measurement comparison is invalid.
- `NON_PASS`: at least one mandatory item is not PASS.

“Proxy” energy/carbon is an estimate, never a direct measurement. Historical
run tables are useful engineering records but do not prove a research KPI.
