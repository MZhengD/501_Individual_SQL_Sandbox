"""Compatibility import path for the CSV validator.

The canonical implementation lives in :mod:`schemaguard.csv_validator`.
This module keeps ``Code/src/csv_validator.py`` importable without duplicating
validation logic.
"""

from schemaguard.csv_validator import validate_csv

__all__ = ["validate_csv"]
