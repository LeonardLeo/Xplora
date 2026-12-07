"""Xplora: a local toolkit for understanding and preparing tabular data."""
from .workspace import Xplora
from .quality import ColumnRule, validate
from .clean import CleaningResult, clean
from .stats import compare_means, compare_proportions, adjust_pvalues, compare_paired, compare_ranks
from .compare import compare_datasets
from .features import inspect_features
from .visuals import missingness_chart
from .preprocessing import NumericPreprocessor
from .mixed import MixedPreprocessor
from .persistence import save_plan, load_plan
from .engineering import Feature, derive_features
from .anomaly import DistanceDetector
from .regression import regression_diagnostics
from .reduction import PCATransformer
from .calibration import calibrate_detector, evaluate_detector
from .readiness import Readiness, AcceptanceRule, Change, assess, verify_record
from .contracts import ContractRule, evaluate_contract
from .conditional import Condition, ConditionalRule, evaluate_conditional
from .reconcile import reconcile
from .risk import prioritise
from .readiness_report import readiness_html, readiness_interactive_html
from .policy import Policy
from .fingerprint import dataset_fingerprint
from .audit import verify_snapshots

__all__ = ["Xplora", "ColumnRule", "validate", "CleaningResult", "clean",
           "compare_means", "compare_proportions", "adjust_pvalues", "compare_paired", "compare_ranks", "compare_datasets", "inspect_features", "missingness_chart", "NumericPreprocessor", "MixedPreprocessor", "save_plan", "load_plan", "Feature", "derive_features", "DistanceDetector", "regression_diagnostics", "PCATransformer", "calibrate_detector", "evaluate_detector", "Readiness", "AcceptanceRule", "Change", "assess", "verify_record", "ContractRule", "evaluate_contract", "Condition", "ConditionalRule", "evaluate_conditional", "reconcile", "prioritise", "readiness_html", "readiness_interactive_html", "Policy", "dataset_fingerprint", "verify_snapshots"]
