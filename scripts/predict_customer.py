"""predict_customer.py – Interactive customer subscription predictor.

Uses the saved O3 multi-fidelity model bundle to estimate whether a bank
customer is likely to subscribe to a term deposit.

Usage examples
--------------
# Quick demonstration with a synthetic sample profile (clearly labelled):
    python scripts/predict_customer.py --sample

# Provide a customer record via command-line flags:
    python scripts/predict_customer.py \\
        --age 35 --job technician --marital married \\
        --education secondary --default no --balance 1500 \\
        --housing yes --loan no --contact cellular \\
        --day 15 --month may --campaign 1 --pdays -1 \\
        --previous 0 --poutcome unknown

# Interactive prompts (one field at a time):
    python scripts/predict_customer.py --interactive

# Read a customer record from a JSON file:
    python scripts/predict_customer.py --input-json customer.json

# Batch prediction from CSV (writes to a NEW file, never overwrites source):
    python scripts/predict_customer.py \\
        --batch data/customers.csv --output results/predictions.csv

# Business-impact scenario calculator:
    python scripts/predict_customer.py --business-impact

# Specify an alternative model bundle:
    python scripts/predict_customer.py --sample \\
        --model results/models/o3_multifidelity_20261011T064029Z_a3d7789e.joblib

LIMITATIONS
-----------
* Global permutation feature importance is computed across the *validation*
  dataset, not for the individual customer being predicted.  It shows which
  features the model relies on in general, not why it gave this specific score.
* The optimal decision threshold (0.2591) was chosen to maximise F1 on the
  validation split.  It may not match your operational precision/recall needs.
* The business-impact calculator uses stated assumptions, not measured outcomes.
  All revenue and cost figures are illustrative.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path
from typing import Any

# Ensure UTF-8 output on Windows terminals that default to cp1252.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import joblib
import pandas as pd

# ---------------------------------------------------------------------------
# Constants – derived from the saved model bundle and training schema
# ---------------------------------------------------------------------------

FEATURE_NAMES: list[str] = [
    "age",
    "job",
    "marital",
    "education",
    "default",
    "balance",
    "housing",
    "loan",
    "contact",
    "day",
    "month",
    "campaign",
    "pdays",
    "previous",
    "poutcome",
]

NUMERIC_RANGES: dict[str, tuple[float, float]] = {
    "age": (18, 120),
    "balance": (-20_000, 200_000),
    "day": (1, 31),
    "campaign": (1, 999),
    "pdays": (-1, 999),
    "previous": (0, 999),
}

CATEGORICAL_DOMAINS: dict[str, tuple[str, ...]] = {
    "job": (
        "admin.", "blue-collar", "entrepreneur", "housemaid", "management",
        "retired", "self-employed", "services", "student", "technician",
        "unemployed", "unknown",
    ),
    "marital": ("divorced", "married", "single"),
    "education": ("primary", "secondary", "tertiary", "unknown"),
    "default": ("no", "yes"),
    "housing": ("no", "yes"),
    "loan": ("no", "yes"),
    "contact": ("cellular", "telephone", "unknown"),
    "month": (
        "apr", "aug", "dec", "feb", "jan", "jul",
        "jun", "mar", "may", "nov", "oct", "sep",
    ),
    "poutcome": ("failure", "other", "success", "unknown"),
}

DEFAULT_THRESHOLD: float = 0.50
RESULTS_DIR = Path("results")
MODELS_DIR = RESULTS_DIR / "models"
METRICS_DIR = RESULTS_DIR / "metrics"

# Illustrative sample – SYNTHETIC, not a real customer record.
SAMPLE_PROFILE: dict[str, Any] = {
    "age": 35,
    "job": "technician",
    "marital": "married",
    "education": "secondary",
    "default": "no",
    "balance": 1500,
    "housing": "yes",
    "loan": "no",
    "contact": "cellular",
    "day": 15,
    "month": "may",
    "campaign": 1,
    "pdays": -1,
    "previous": 0,
    "poutcome": "unknown",
}

# ---------------------------------------------------------------------------
# Model loading
# ---------------------------------------------------------------------------


def _find_latest_multifidelity_bundle() -> Path:
    """Return the path to the most-recently written O3 multi-fidelity bundle."""
    bundles = sorted(MODELS_DIR.glob("o3_multifidelity_*.joblib"))
    if not bundles:
        raise FileNotFoundError(
            f"No multi-fidelity model bundle found in '{MODELS_DIR}'. "
            "Run the optimizer first or supply --model explicitly."
        )
    return bundles[-1]


def load_bundle(model_path: str | Path | None = None) -> dict[str, Any]:
    """Load and lightly validate a saved model bundle.

    Parameters
    ----------
    model_path:
        Path to a ``*.joblib`` bundle.  When *None* the latest O3 bundle is
        discovered automatically.

    Returns
    -------
    dict
        The bundle dictionary.

    Raises
    ------
    FileNotFoundError
        The bundle file does not exist.
    KeyError
        The bundle is missing a required key.
    """
    path = Path(model_path) if model_path else _find_latest_multifidelity_bundle()
    if not path.exists():
        raise FileNotFoundError(f"Model bundle not found: {path}")
    bundle = joblib.load(path)
    required = {"estimator", "preprocessor", "classes"}
    missing = required - bundle.keys()
    if missing:
        raise KeyError(
            f"Bundle '{path}' is missing required keys: {sorted(missing)}"
        )
    return bundle


def _load_metrics_json(bundle_path: Path) -> dict[str, Any] | None:
    """Attempt to load the matching metrics JSON.  Returns None on failure."""
    stem = bundle_path.stem
    metrics_path = METRICS_DIR / f"{stem}.json"
    if metrics_path.exists():
        try:
            with metrics_path.open(encoding="utf-8") as fh:
                return json.load(fh)
        except Exception:  # noqa: BLE001
            return None
    return None


# ---------------------------------------------------------------------------
# Input validation
# ---------------------------------------------------------------------------


def validate_customer(record: dict[str, Any]) -> list[str]:
    """Validate a single customer record against the trained feature schema.

    Returns a list of error messages.  An empty list means the record is valid.
    """
    errors: list[str] = []

    missing = [f for f in FEATURE_NAMES if f not in record]
    if missing:
        errors.append(f"Missing required fields: {', '.join(missing)}")
        return errors

    for col, (lo, hi) in NUMERIC_RANGES.items():
        val = record[col]
        try:
            num = float(val)
        except (TypeError, ValueError):
            errors.append(f"'{col}' must be numeric; got {val!r}")
            continue
        if not math.isfinite(num):
            errors.append(f"'{col}' must be a finite number; got {val!r}")
            continue
        if not (lo <= num <= hi):
            errors.append(
                f"'{col}' value {num} is outside the expected range [{lo}, {hi}]"
            )

    for col, allowed in CATEGORICAL_DOMAINS.items():
        val = str(record[col]).strip().lower()
        if val not in allowed:
            errors.append(
                f"'{col}' value {record[col]!r} is not recognised. "
                f"Allowed values: {', '.join(allowed)}"
            )

    return errors


# ---------------------------------------------------------------------------
# Core prediction
# ---------------------------------------------------------------------------


def predict(
    record: dict[str, Any],
    bundle: dict[str, Any],
) -> dict[str, Any]:
    """Run inference for a single validated customer record.

    Returns
    -------
    dict with keys:
        probability_yes, latency_ms, decision_default_th, decision_optimal_th,
        optimal_threshold_used (float or None)
    """
    df = pd.DataFrame([{f: record[f] for f in FEATURE_NAMES}])

    preprocessor = bundle["preprocessor"]
    estimator = bundle["estimator"]
    classes: list[str] = list(bundle["classes"])
    yes_index = classes.index("yes")

    t0 = time.perf_counter()
    X = preprocessor.transform(df)
    probs = estimator.predict_proba(X)
    latency_ms = (time.perf_counter() - t0) * 1_000

    p_yes = float(probs[0, yes_index])
    optimal_threshold: float | None = bundle.get("optimal_decision_threshold")

    return {
        "probability_yes": p_yes,
        "latency_ms": latency_ms,
        "decision_default_th": "yes" if p_yes >= DEFAULT_THRESHOLD else "no",
        "decision_optimal_th": (
            "yes" if (optimal_threshold is not None and p_yes >= optimal_threshold) else "no"
        ),
        "optimal_threshold_used": optimal_threshold,
    }


# ---------------------------------------------------------------------------
# Batch prediction
# ---------------------------------------------------------------------------


def predict_batch(
    input_csv: str | Path,
    output_csv: str | Path,
    bundle: dict[str, Any],
) -> pd.DataFrame:
    """Run inference for every row in *input_csv* and save to *output_csv*.

    The source file is never overwritten.  All original columns are preserved.

    Raises
    ------
    ValueError
        Input and output paths resolve to the same file, or the CSV is missing
        required columns.
    FileNotFoundError
        input_csv does not exist.
    """
    in_path = Path(input_csv).resolve()
    out_path = Path(output_csv).resolve()

    if in_path == out_path:
        raise ValueError(
            "output_csv must differ from input_csv to avoid overwriting the source. "
            f"Both resolved to: {in_path}"
        )

    if not in_path.exists():
        raise FileNotFoundError(f"Input CSV not found: {in_path}")

    df = pd.read_csv(in_path)

    missing_cols = [c for c in FEATURE_NAMES if c not in df.columns]
    if missing_cols:
        raise ValueError(
            f"Input CSV is missing required columns: {', '.join(missing_cols)}"
        )

    preprocessor = bundle["preprocessor"]
    estimator = bundle["estimator"]
    classes: list[str] = list(bundle["classes"])
    yes_index = classes.index("yes")
    optimal_threshold: float | None = bundle.get("optimal_decision_threshold")

    X = preprocessor.transform(df[FEATURE_NAMES])
    probs = estimator.predict_proba(X)
    p_yes = probs[:, yes_index]

    out_df = df.copy()
    out_df["predicted_probability"] = p_yes
    out_df["prediction_default_th0_50"] = pd.Series(
        (p_yes >= DEFAULT_THRESHOLD).astype(int), index=out_df.index
    ).map({1: "yes", 0: "no"})
    if optimal_threshold is not None:
        out_df["prediction_optimal_th"] = pd.Series(
            (p_yes >= optimal_threshold).astype(int), index=out_df.index
        ).map({1: "yes", 0: "no"})
        out_df["optimal_threshold"] = optimal_threshold
    else:
        out_df["prediction_optimal_th"] = "unavailable"
        out_df["optimal_threshold"] = None

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_df.to_csv(out_path, index=False)
    return out_df


# ---------------------------------------------------------------------------
# Business-impact calculator
# ---------------------------------------------------------------------------


def business_impact_report(
    campaign_size: int = 10_000,
    cost_per_contact: float = 5.0,
    revenue_per_conversion: float = 150.0,
    baseline_conversion_rate: float = 0.117,
    model_precision: float | None = None,
    model_recall: float | None = None,
    optimal_threshold: float | None = None,
) -> str:
    """Return a formatted business-impact scenario report.

    All campaign-size, cost, and revenue figures are ASSUMPTIONS.
    Model precision/recall come from saved test-set metrics when available.
    """
    lines: list[str] = []
    sep = "-" * 62

    lines += [
        sep,
        "  BUSINESS-IMPACT SCENARIO CALCULATOR",
        "  (All assumptions are explicitly labelled.)",
        sep,
        "",
        "==  STATED ASSUMPTIONS  ==================================",
        f"  Campaign outreach size      : {campaign_size:>10,} customers",
        f"  Cost per phone contact      : ${cost_per_contact:>10.2f}",
        f"  Revenue per new deposit     : ${revenue_per_conversion:>10.2f}",
        f"  Baseline conversion rate    : {baseline_conversion_rate * 100:>9.1f}%  "
        "(historic, unaided, from dataset)",
        "",
        "==  UNTARGETED BASELINE  =================================",
    ]

    baseline_conversions = round(campaign_size * baseline_conversion_rate)
    baseline_cost = campaign_size * cost_per_contact
    baseline_revenue = baseline_conversions * revenue_per_conversion
    baseline_net = baseline_revenue - baseline_cost

    lines += [
        f"  Contacts made               : {campaign_size:>10,}",
        f"  Expected conversions        : {baseline_conversions:>10,}",
        f"  Total outreach cost         : ${baseline_cost:>10,.2f}",
        f"  Expected gross revenue      : ${baseline_revenue:>10,.2f}",
        f"  Estimated net outcome       : ${baseline_net:>10,.2f}",
        "",
        "==  MODEL-ASSISTED TARGETING  ============================",
    ]

    if model_precision is not None and model_recall is not None:
        th_str = f" at threshold {optimal_threshold:.4f}" if optimal_threshold else ""
        lines.append(f"  Source: saved test-set metrics{th_str}  (MEASURED)")
        lines.append(f"  Model precision             : {model_precision * 100:>9.1f}%  (MEASURED)")
        lines.append(f"  Model recall                : {model_recall * 100:>9.1f}%  (MEASURED)")

        true_positives_in_pool = round(campaign_size * baseline_conversion_rate)
        model_tp = round(true_positives_in_pool * model_recall)
        contacts_needed = (
            round(model_tp / model_precision) if model_precision > 0 else campaign_size
        )
        contacts_needed = min(contacts_needed, campaign_size)
        model_cost = contacts_needed * cost_per_contact
        model_revenue = model_tp * revenue_per_conversion
        model_net = model_revenue - model_cost
        contact_reduction = campaign_size - contacts_needed

        lines += [
            f"  Estimated contacts needed   : {contacts_needed:>10,}",
            f"  Estimated conversions found : {model_tp:>10,}",
            f"  Estimated outreach cost     : ${model_cost:>10,.2f}",
            f"  Estimated gross revenue     : ${model_revenue:>10,.2f}",
            f"  Estimated net outcome       : ${model_net:>10,.2f}",
            f"  Contact reduction vs untarg : {contact_reduction:>10,} fewer contacts (ESTIMATE)",
        ]
    else:
        lines += [
            "  !  Model precision/recall not available.",
            "     Cannot compute targeted-campaign estimates.",
        ]

    lines += [
        "",
        "==  IMPORTANT CAVEATS  ===================================",
        "  * All figures are PROJECTIONS based on STATED ASSUMPTIONS.",
        "  * No real campaign has been run. No actual savings are claimed.",
        "  * Precision/recall are from a held-out test split (n=9,043).",
        "    They may not transfer to new cohorts or future campaigns.",
        "  * Actual outcomes depend on caller skill, product attractiveness,",
        "    economic conditions, and factors outside this model.",
        sep,
    ]

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Feature importance helper
# ---------------------------------------------------------------------------


def _format_importance(metrics: dict[str, Any] | None) -> str | None:
    """Return a formatted global importance table, or None if data is absent."""
    if metrics is None:
        return None
    try:
        top = metrics["explainability"]["feature_importance"]["top_features"]
        scoring = metrics["explainability"]["feature_importance"].get("scoring", "roc_auc")
        n_repeats = metrics["explainability"]["feature_importance"].get("n_repeats", "?")
    except (KeyError, TypeError):
        return None

    lines = [
        f"  Global permutation importance  (metric: {scoring}, {n_repeats} repeats, validation set)",
        "  !  This reflects the model's general reliance on each feature",
        "     across the validation dataset.  It is NOT a local explanation",
        "     for this individual prediction (no SHAP/LIME was run).",
        "",
        f"  {'Rank':<5} {'Feature':<42} {'Mean Δ AUC':>12} {'Std':>10}",
        "  " + "-" * 72,
    ]
    for rank, feat in enumerate(top[:10], start=1):
        lines.append(
            f"  {rank:<5} {feat['feature']:<42} "
            f"{feat['importance_mean']:>12.5f} {feat['importance_std']:>10.5f}"
        )
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Display helper
# ---------------------------------------------------------------------------


def _print_prediction(
    result: dict[str, Any],
    label: str = "",
    importance_text: str | None = None,
) -> None:
    sep = "-" * 62
    print(f"\n{sep}")
    if label:
        print(f"  {label}")
        print(sep)

    p = result["probability_yes"]
    print(f"\n  P(subscribe = yes)            : {p:.4f}  ({p * 100:.1f}%)")
    print(f"  Decision @ threshold 0.50     : {result['decision_default_th'].upper()}")

    opt_th = result["optimal_threshold_used"]
    if opt_th is not None:
        print(
            f"  Decision @ threshold {opt_th:.4f}  : "
            f"{result['decision_optimal_th'].upper()}"
        )
        print("    \\- Validation-optimised threshold (maximises F1 on held-out split)")
    else:
        print("  Optimal threshold             : NOT AVAILABLE in saved bundle")

    print(f"\n  Inference latency             : {result['latency_ms']:.2f} ms")

    if importance_text:
        print(f"\n{sep}")
        print(importance_text)

    print(f"\n{sep}\n")


# ---------------------------------------------------------------------------
# Interactive prompt
# ---------------------------------------------------------------------------


def _prompt_customer() -> dict[str, Any]:
    """Interactively prompt for all 15 required fields."""
    print("\nEnter the customer attributes (type 'help' for allowed values):\n")
    record: dict[str, Any] = {}
    for feat in FEATURE_NAMES:
        while True:
            if feat in CATEGORICAL_DOMAINS:
                hint = f"  [{', '.join(CATEGORICAL_DOMAINS[feat])}]"
            else:
                lo, hi = NUMERIC_RANGES[feat]
                hint = f"  [numeric {lo}..{hi}]"
            raw = input(f"  {feat}{hint}: ").strip()
            if raw.lower() == "help":
                if feat in CATEGORICAL_DOMAINS:
                    print(f"    Allowed: {', '.join(CATEGORICAL_DOMAINS[feat])}")
                else:
                    lo, hi = NUMERIC_RANGES[feat]
                    print(f"    Numeric in range [{lo}, {hi}]")
                continue
            if not raw:
                print("    (field is required)")
                continue
            if feat in NUMERIC_RANGES:
                try:
                    record[feat] = float(raw)
                    break
                except ValueError:
                    print("    Must be a number.")
            else:
                record[feat] = raw
                break
    return record


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description=(
            "Predict bank term-deposit subscription probability "
            "using the saved AutoML model."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    p.add_argument(
        "--model", default=None, metavar="PATH",
        help="Path to a saved joblib bundle. Default: latest o3_multifidelity_*.joblib",
    )

    mode = p.add_mutually_exclusive_group()
    mode.add_argument(
        "--sample", action="store_true",
        help="Run with an illustrative SYNTHETIC sample profile.",
    )
    mode.add_argument(
        "--interactive", action="store_true",
        help="Interactively prompt for all 15 customer attributes.",
    )
    mode.add_argument(
        "--input-json", metavar="PATH",
        help="Path to a JSON file containing a single customer record.",
    )
    mode.add_argument(
        "--batch", metavar="INPUT_CSV",
        help="Run batch prediction on a CSV file.",
    )

    p.add_argument(
        "--output", metavar="OUTPUT_CSV",
        help="Output CSV path for batch predictions (required with --batch).",
    )
    p.add_argument(
        "--business-impact", action="store_true",
        help="Show business-impact scenario report (uses stated assumptions).",
    )

    for feat in FEATURE_NAMES:
        if feat in NUMERIC_RANGES:
            lo, hi = NUMERIC_RANGES[feat]
            p.add_argument(
                f"--{feat}", type=float, metavar="N",
                help=f"Numeric [{lo}, {hi}].",
            )
        else:
            p.add_argument(
                f"--{feat}", type=str, metavar="V",
                help=f"One of: {', '.join(CATEGORICAL_DOMAINS[feat])}.",
            )
    return p


def main(argv: list[str] | None = None) -> int:  # noqa: C901
    parser = _build_parser()
    args = parser.parse_args(argv)

    feature_flags_given = any(
        getattr(args, f.replace("-", "_"), None) is not None for f in FEATURE_NAMES
    )

    if not (
        args.sample or args.interactive or args.input_json
        or args.batch or feature_flags_given or args.business_impact
    ):
        print("No input mode specified. Defaulting to --sample (synthetic demo).")
        args.sample = True

    # Load bundle
    try:
        bundle = load_bundle(args.model)
    except (FileNotFoundError, KeyError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    bundle_path = (
        Path(args.model) if args.model else _find_latest_multifidelity_bundle()
    )
    metrics = _load_metrics_json(bundle_path)
    importance_text = _format_importance(metrics)

    # Business-impact only (no prediction input)
    if args.business_impact and not (
        args.sample or args.interactive or args.input_json
        or args.batch or feature_flags_given
    ):
        opt_th = bundle.get("optimal_decision_threshold")
        precision: float | None = None
        recall: float | None = None
        if metrics:
            try:
                om = metrics["test_metrics_optimal_threshold"]
                precision = float(om["precision"])
                recall = float(om["recall"])
            except (KeyError, TypeError):
                pass
        print(business_impact_report(
            model_precision=precision,
            model_recall=recall,
            optimal_threshold=opt_th,
        ))
        return 0

    # Batch mode
    if args.batch:
        if not args.output:
            print(
                "ERROR: --output OUTPUT_CSV is required with --batch.",
                file=sys.stderr,
            )
            return 1
        try:
            out_df = predict_batch(args.batch, args.output, bundle)
        except (FileNotFoundError, ValueError) as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1

        n = len(out_df)
        n_pos_default = (out_df["prediction_default_th0_50"] == "yes").sum()
        n_pos_optimal = (
            (out_df["prediction_optimal_th"] == "yes").sum()
            if "prediction_optimal_th" in out_df.columns
            else "N/A"
        )
        print(f"\nBatch prediction complete.")
        print(f"  Input rows                    : {n}")
        print(f"  Predicted 'yes' (th=0.50)     : {n_pos_default}")
        opt_th = bundle.get("optimal_decision_threshold")
        if opt_th is not None:
            print(f"  Predicted 'yes' (th={opt_th:.4f}) : {n_pos_optimal}")
        print(f"  Output saved to               : {Path(args.output).resolve()}\n")

        if args.business_impact:
            precision_: float | None = None
            recall_: float | None = None
            if metrics:
                try:
                    om = metrics["test_metrics_optimal_threshold"]
                    precision_ = float(om["precision"])
                    recall_ = float(om["recall"])
                except (KeyError, TypeError):
                    pass
            print(business_impact_report(
                campaign_size=n,
                model_precision=precision_,
                model_recall=recall_,
                optimal_threshold=bundle.get("optimal_decision_threshold"),
            ))
        return 0

    # Single-record modes
    demo_label = ""
    if args.sample:
        record = dict(SAMPLE_PROFILE)
        demo_label = (
            "SYNTHETIC DEMONSTRATION PROFILE  —  NOT a real customer record."
        )
    elif args.interactive:
        record = _prompt_customer()
        demo_label = "Interactive customer record"
    elif args.input_json:
        json_path = Path(args.input_json)
        if not json_path.exists():
            print(f"ERROR: JSON file not found: {json_path}", file=sys.stderr)
            return 1
        with json_path.open(encoding="utf-8") as fh:
            record = json.load(fh)
        demo_label = f"Customer from {json_path.name}"
    else:
        record = {}
        for feat in FEATURE_NAMES:
            val = getattr(args, feat.replace("-", "_"), None)
            if val is not None:
                record[feat] = val
        demo_label = "Customer from command-line flags"

    errors = validate_customer(record)
    if errors:
        print("\nInput validation failed:", file=sys.stderr)
        for err in errors:
            print(f"  • {err}", file=sys.stderr)
        return 1

    result = predict(record, bundle)
    _print_prediction(result, label=demo_label, importance_text=importance_text)

    if args.business_impact:
        precision_: float | None = None
        recall_: float | None = None
        if metrics:
            try:
                om = metrics["test_metrics_optimal_threshold"]
                precision_ = float(om["precision"])
                recall_ = float(om["recall"])
            except (KeyError, TypeError):
                pass
        print(business_impact_report(
            model_precision=precision_,
            model_recall=recall_,
            optimal_threshold=bundle.get("optimal_decision_threshold"),
        ))

    return 0


if __name__ == "__main__":
    sys.exit(main())
