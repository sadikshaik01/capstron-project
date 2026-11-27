# Viva Preparation

## One-minute explanation

This project is a budget-aware AutoML orchestrator for Bank Marketing data. O2
is the FLAML reference search. O3 is a custom Successive Halving controller:
it evaluates more candidates cheaply at low fidelity, prunes weaker candidates,
then performs Pareto-based selection only among full-fidelity finalists. The
system records model artifacts, predictions, resource telemetry, explainability
and API/dashboard views.

## Key points to explain honestly

- `duration` is excluded because it is only known after a marketing call and
  would leak outcome-related information.
- Validation selects models and thresholds; a genuinely locked acceptance
  partition is needed for final research claims.
- The historic fixed test split was reused before correction, so old outputs
  are exploratory—not independent acceptance evidence.
- Energy/carbon figures are software/TDP estimates on this host, not physical
  power-meter readings.
- O3 being custom and operational does not itself prove it outperforms O2;
  that requires controlled equal-envelope experiments.

## Likely questions

**Why is the current acceptance result non-PASS?**  Because the evidence is
methodologically insufficient/invalid for final acceptance, not because the
software hides the limitation.

**How would you complete it?**  Obtain an assessor-controlled independent
partition, lock its digest, run O2/O3 under the same resources, repeat timing
conditions at least 30 times, and regenerate the evidence-based report.

**What is the contribution beyond a library?**  O3 contains project-owned
multi-fidelity candidate sampling, fidelity scheduling, promotion/pruning,
full-fidelity eligibility, Pareto constraints, and auditable selection—not a
single call to FLAML.
