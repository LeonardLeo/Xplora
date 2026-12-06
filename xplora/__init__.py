"""Xplora: a local toolkit for understanding and preparing tabular data."""
from .workspace import Xplora
from .quality import ColumnRule, validate
from .clean import CleaningResult, clean
from .stats import compare_means
from .compare import compare_datasets
from .features import inspect_features
from .visuals import missingness_chart

__all__ = ["Xplora", "ColumnRule", "validate", "CleaningResult", "clean",
           "compare_means", "compare_datasets", "inspect_features", "missingness_chart"]
