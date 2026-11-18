"""Loading, validation, preprocessing, and leakage-safe splitting utilities."""

from .loader import DEFAULT_BANK_MARKETING_PATH, DataLoadingError, load_dataset
from .registry import (
    DatasetRegistrationError,
    build_dataset_manifest,
    fingerprint_file,
    load_and_validate_registered_dataset,
)
from .preprocessing import (
    DEFAULT_EXCLUDED_FEATURES,
    PreprocessedSplit,
    build_preprocessor,
    fit_transform_splits,
)
from .splitter import DatasetSplit, SplitConfigurationError, split_dataset
from .validator import (
    BANK_MARKETING_COLUMNS,
    BANK_MARKETING_NUMERIC_COLUMNS,
    DatasetValidationError,
    ValidationIssue,
    ValidationReport,
    validate_bank_marketing_dataset,
    validate_dataset,
)

__all__ = [
    "BANK_MARKETING_COLUMNS",
    "BANK_MARKETING_NUMERIC_COLUMNS",
    "DEFAULT_BANK_MARKETING_PATH",
    "DEFAULT_EXCLUDED_FEATURES",
    "DataLoadingError",
    "DatasetRegistrationError",
    "DatasetSplit",
    "DatasetValidationError",
    "PreprocessedSplit",
    "SplitConfigurationError",
    "ValidationIssue",
    "ValidationReport",
    "build_preprocessor",
    "build_dataset_manifest",
    "fingerprint_file",
    "fit_transform_splits",
    "load_dataset",
    "load_and_validate_registered_dataset",
    "split_dataset",
    "validate_bank_marketing_dataset",
    "validate_dataset",
]

