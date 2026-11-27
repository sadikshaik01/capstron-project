# Mandatory Negative-Test Report

The automated harness records NT-1 through NT-6 in
`results/acceptance/acceptance_report_current.json`. The current suite tests
detection and safe response, not a claim that the research KPIs have passed.

| Test | Trigger | Safe response | Recovery |
|---|---|---|---|
| NT-1 | Injected failed quality-under-budget condition | Overall acceptance stays non-PASS | Obtain valid equal-envelope independent O2/O3 evidence. |
| NT-2 | Invalid/incomplete Bank Marketing schema | Reject before search; no accepted result | Correct data and revalidate. |
| NT-3 | Exploratory historical result presented as independent | Classify as non-independent | Use separate locked acceptance data. |
| NT-4 | O3 checked for library-only implementation | Identify custom Successive Halving/Pareto module | Restore separately testable logic if absent. |
| NT-5 | Budget/parallelism mismatch | Reject comparison from KPI calculation | Re-run both methods under one frozen envelope. |
| NT-6 | Injected direct-meter vs TDP-proxy energy mismatch | Reject energy comparison | Use same method and boundary for both methods. |

Additional error contracts are tested in the API suite: malformed JSON,
invalid preview limits, unknown experiment task type, invalid prediction
payloads, and non-finite numeric values return client errors instead of silent
fallbacks.

These tests preserve history: the acceptance harness does not overwrite the
legacy report or database unless `--persist` is explicitly supplied.
