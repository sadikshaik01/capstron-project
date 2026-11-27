# Evidence Manifest and Claim Policy

## 1. Scope and evidence classes

This manifest controls how KLCAP-2026-00160 records may be used. It does not
delete or invalidate the engineering value of prior work; it prevents historical
or incomplete evidence from being relabelled as independent acceptance evidence.

| Class | Definition | Permitted claim |
|---|---|---|
| `historical_exploratory` | A pre-correction result, a result from the repeatedly used local test split, or a run lacking a frozen comparable envelope. | Development observation only. It may illustrate behaviour but cannot satisfy AC-3 or a university KPI requiring independent evidence. |
| `controlled_development` | A new run with a stored config and manifest, but using the local development test split. | Regression/comparison evidence only; label the partition reused. |
| `independent_acceptance` | A run against an assessor-controlled or demonstrably untouched locked partition, with this manifest completed before evaluation. | May support acceptance only after KPI-specific sufficiency checks pass. |
| `invalid` | A record with data leakage, incompatible resource/data envelope, missing required provenance, or fabricated/synthetic measurements presented as observations. | Must not support a metric or acceptance status. |

## 2. Current repository evidence status

- Primary benchmark: `bank/bank-full.csv`, SHA-256
  `d1513ec63b385506f7cfce9f2c5caa9fe99e7ba4e8c3fa264b3aaf0f849ed32d`.
- The deterministic 64/16/20 split (seed 42) is useful for reproducible
  development, but it has already been evaluated repeatedly by stored baseline
  and O3 artifacts. It is therefore `historical_exploratory` for final
  acceptance, not an untouched test set.
- Existing `results/` files and SQLite rows are preserved as historical records.
  They are not retroactively edited to manufacture a valid experiment.
- Direct hardware energy telemetry is unsupported in the observed environment.
  CPU-TDP calculations, when present, are estimates and must remain labelled as
  `estimated_energy_proxy` and `estimated_carbon_proxy`.
- Existing O2/O3 histories include incomparable budgets/seeds and incomplete
  energy fields. They cannot establish a valid KPI-2 or KPI-5 comparison.

## 3. Required fields for every future experiment record

The runner must capture these values before a result can enter a comparison:

```json
{
  "evidence_class": "controlled_development | independent_acceptance",
  "experiment_id": "immutable run identifier",
  "created_at_utc": "ISO-8601 UTC timestamp",
  "code_revision": "git commit or explicit uncommitted-work fingerprint",
  "dataset": {
    "path_or_registry_id": "...",
    "sha256": "...",
    "source_url": "URL or null with reason",
    "access_date": "YYYY-MM-DD or null with reason",
    "licence_or_permission": "known value or pending"
  },
  "partition": {
    "partition_id": "opaque immutable ID",
    "split_algorithm": "...",
    "seed": 42,
    "ratios": [0.64, 0.16, 0.20],
    "row_id_digest": "SHA-256 of canonical sorted row identifiers",
    "locked_before_run": true,
    "previous_evaluation_count": 0
  },
  "envelope": {
    "budget_seconds": 0,
    "n_jobs_configured": 1,
    "n_jobs_effective": 1,
    "estimator_space": ["..."],
    "software_versions": {},
    "hardware_metadata": {}
  },
  "measurements": {
    "duration_clock": "perf_counter",
    "measurement_boundary": "named start/end events",
    "energy_method": "direct | estimated_tdp_proxy | unavailable",
    "carbon_method": "direct | estimated_from_energy | unavailable"
  }
}
```

The manifest must be written before final test inference and made immutable (for
example, content-addressed or stored in an assessor-controlled location). Hashes
must be calculated over canonical bytes and canonical row identifiers so they can
be independently reproduced.

## 4. Independent final-acceptance protocol

1. An assessor or independent custodian supplies a locked final partition, or a
   new external dataset/workload, after model/search choices are frozen.
2. Record dataset and partition fingerprints, the code revision, frozen O2/O3
   configurations, and resource envelope **before** revealing/evaluating labels.
3. Run O2 and O3 under the same data, search space assumptions, worker limit,
   software/hardware envelope, and named measurement boundary. Record every
   failure and exclude no failures silently.
4. Store run IDs and raw per-trial/candidate observations. For time-to-target,
   collect at least 30 measured trials per condition before computing p50/p95/p99.
5. Calculate KPIs from linked records. Use `INCONCLUSIVE` when trial count or
   measurement coverage is insufficient; use `INVALID` when envelopes differ.
6. Keep the assessor blind to development results where feasible, then publish an
   evidence index linking each reported value to raw data, config, and code.

Until step 1 is completed, any independent acceptance conclusion is
**INCONCLUSIVE**, rather than PASS.

## 5. Claim-to-source map

| Claim | Acceptable source | Current status |
|---|---|---|
| Dataset shape, target distribution, and leakage-feature exclusion | CSV digest + validator/split/preprocessing tests | Development evidence available. |
| O2/O3 search mechanics | Source code + unit/integration traces | Implementation may be tested; not itself comparative acceptance evidence. |
| Quality, calibration, regret, and selection stability KPI values | Linked pair/group of valid independent experiment records and calculation output | INCONCLUSIVE pending a locked independent partition and sufficient runs. |
| Time-to-target KPI | At least 30 comparable measured trials per condition | INCONCLUSIVE with current history. |
| Energy-per-candidate KPI | Comparable direct or equally modelled energy measurements with identical boundary | INCONCLUSIVE with current history. |
| Carbon impact | Clearly labelled calculation from a declared energy method and carbon-intensity source | Estimate only unless direct energy and source data are available. |
| Generalisation/impact | Pre-registered external validation or stakeholder evidence | Not demonstrated by the local Bank Marketing benchmark alone. |

