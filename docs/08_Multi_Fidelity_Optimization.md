# 08. Multi-Fidelity Optimization

## Core Idea
Instead of training every model on 100% of `X_train` (`28,934` rows), `SuccessiveHalvingController` (`src/optimization/successive_halving.py`) evaluates candidates across increasing **fidelity rungs**:
- **Rung 1 (`12.5%` = `3,616` rows):** Evaluates all `12` sampled candidates. Promotes top `6`, marks `6` as `STOPPED_EARLY`.
- **Rung 2 (`25.0%` = `7,233` rows):** Evaluates `6` promoted candidates. Promotes top `3`, marks `3` as `STOPPED_EARLY`.
- **Rung 3 (`50.0%` = `14,467` rows):** Evaluates `3` promoted candidates. With `min_finalists: 3` (`configs/multifidelity.yaml`), keeps all `3` promising finalists (`0` pruned at Rung 3) so Pareto selection has multiple full-fidelity candidates to compare.
- **Rung 4 (`100.0%` = `28,934` rows):** Evaluates the `3` finalists on full training data (`COMPLETED`), totaling **24 evaluations** (`12 + 6 + 3 + 3`).

*(In the earlier `0a6a38e4` run with `min_finalists=1`, Rung 3 pruned `2` candidates so `12 → 6 → 3 → 1` = `22` evaluations in `28.7765 s`.)*

## Budget Enforcement & Early Stopping
Before **every rung** and **every candidate**, `SuccessiveHalvingController.run()` checks:
```python
elapsed_now = time.perf_counter() - start_wall
if elapsed_now >= time_limit:
    break
```
If the wall-clock budget expires before any full-fidelity candidate completes, `run_multifidelity_experiment()` raises a safe `RuntimeError` instead of selecting an under-trained partial-fidelity model.
