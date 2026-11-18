# Model Card — O3 Run `o3_multifidelity_20261110T140247Z_0a6a38e4`

## Intended use

Pre-contact ranking of Bank Marketing customers for term-deposit outreach. It is not causal evidence, credit advice, or a validated model for a different dataset, population, campaign, or post-call decision.

## Model and selection

- Estimator: `RandomForestClassifier`.
- Selected configuration: 100 trees, depth 13, `max_features=0.5`, `min_samples_split=10`, `min_samples_leaf=1`, Gini criterion.
- Selection: the only completed 100%-fidelity candidate after project-specific successive-halving promotions. Earlier low-fidelity candidates were pruned and were not eligible for final Pareto selection.
- Constraints: validation ROC-AUC ≥0.70. The selected candidate achieved validation ROC-AUC 0.79833 and validation ECE 0.01477.

## Performance and calibration

Held-out-test ROC-AUC is 0.79746; default-threshold F1 is 0.33028; fixed-bin 10-bin ECE is 0.01474. A validation-only F1 threshold of 0.2045 yields held-out F1 0.48992 and recall 0.51701, with lower precision (0.46553). Threshold tuning must not be treated as a causal or business-optimal policy without stakeholder review.

## Explanation

Global explanation uses validation-set permutation importance with ROC-AUC scoring and five repeats. Highest observed features include `contact_unknown`, several month indicators, `pdays`, `day`, and `age`. Importance describes model sensitivity under feature permutation; it does not establish causality. Local explanation is available as dependency-free single-feature zero ablation on an encoded validation row; it reports probability sensitivity, not SHAP values or causal attribution.

## Limitations and risks

- One dataset and one controlled seed do not establish cross-dataset or population generalisation.
- Class imbalance means the default 0.5 threshold has low positive recall.
- Direct hardware energy and carbon emissions are unavailable on this host; proxy energy is not a meter reading.
- Official stakeholder validation and the official PDF are not present in the repository.
