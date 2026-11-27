"""Evidence labelling and locked-partition checks for experiment manifests."""

from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
from typing import Any, Mapping


class AcceptanceLockError(ValueError):
    """Raised when an asserted independent acceptance run lacks a valid lock."""


def resolve_evaluation_evidence(
    evaluation_config: Mapping[str, Any] | None,
    *,
    repo_root: str | Path,
    split_manifest: Mapping[str, Any],
) -> dict[str, Any]:
    """Return an auditable evidence label and validate acceptance locks.

    ``exploratory`` is intentionally the default for this repository because
    historical artifacts already consumed the canonical fixed test partition.
    An ``acceptance`` run requires an external, pre-issued lock file whose
    dataset and split digests exactly match the run.  The lock is evidence of
    procedure, not a substitute for an independent assessor.
    """
    config = dict(evaluation_config or {})
    mode = str(config.get("mode", "exploratory"))
    if mode == "development":
        return {
            "evaluation_mode": mode,
            "classification": "development_only",
            "split_manifest_sha256": split_manifest["split_manifest_sha256"],
            "independent_acceptance": False,
            "notes": "Development result: it must not be used as final acceptance evidence.",
        }
    if mode == "exploratory":
        return {
            "evaluation_mode": mode,
            "classification": "historical_exploratory",
            "split_manifest_sha256": split_manifest["split_manifest_sha256"],
            "independent_acceptance": False,
            "notes": "Exploratory result: test-partition outputs are not independent acceptance evidence.",
        }
    if mode != "acceptance":
        raise AcceptanceLockError(f"Unsupported evaluation mode {mode!r}.")

    partition_id = config.get("acceptance_partition_id")
    lock_value = config.get("acceptance_lock_path")
    if not isinstance(partition_id, str) or not partition_id.strip() or not isinstance(lock_value, str) or not lock_value.strip():
        raise AcceptanceLockError("Acceptance mode requires acceptance_partition_id and acceptance_lock_path.")
    lock_path = Path(lock_value)
    if not lock_path.is_absolute():
        lock_path = Path(repo_root) / lock_path
    if not lock_path.exists():
        raise AcceptanceLockError(f"Acceptance lock file does not exist: {lock_path}")
    try:
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError) as exc:
        raise AcceptanceLockError(f"Acceptance lock file is not valid JSON: {lock_path}") from exc
    if not isinstance(lock, Mapping):
        raise AcceptanceLockError("Acceptance lock must be a JSON object.")
    expected = {
        "partition_id": partition_id,
        "purpose": "independent_acceptance",
        "dataset_sha256": split_manifest.get("dataset_sha256"),
        "split_manifest_sha256": split_manifest.get("split_manifest_sha256"),
    }
    mismatches = [key for key, value in expected.items() if lock.get(key) != value]
    if mismatches:
        raise AcceptanceLockError(f"Acceptance lock does not match this run: {', '.join(mismatches)}.")
    if not isinstance(lock.get("issued_by"), str) or not lock["issued_by"].strip():
        raise AcceptanceLockError("Acceptance lock must identify an issuing authority.")
    return {
        "evaluation_mode": "acceptance",
        "classification": "independent_acceptance",
        "split_manifest_sha256": split_manifest["split_manifest_sha256"],
        "acceptance_partition_id": partition_id,
        "acceptance_lock_sha256": sha256(lock_path.read_bytes()).hexdigest(),
        "independent_acceptance": True,
        "notes": "Acceptance evidence is contingent on the externally issued partition lock and declared system boundary.",
    }
