"""Configuration objects for SchemaGuard Lite."""

from dataclasses import dataclass, field
from typing import Tuple


@dataclass(frozen=True)
class Assumptions:
    """Consumer assumptions used by the compatibility policy."""

    consumer_ignores_unknown_fields: bool = False
    consumer_requires_all_old_fields: bool = True
    consumer_reads_by_position: bool = True
    consumer_accepts_numeric_widening: bool = True
    consumer_accepts_string_numeric_change: bool = False
    consumer_accepts_date_to_datetime: bool = True
    null_ratio_delta_threshold: float = 0.10
    rename_similarity_threshold: float = 0.80


@dataclass(frozen=True)
class Config:
    """Runtime configuration for parsing, validation, and comparison."""

    method: str = "B2"
    max_file_size_mb: int = 50
    max_rows: int = 200_000
    max_columns: int = 200
    null_tokens: Tuple[str, ...] = ("", "NA", "N/A", "NULL", "None", "NaN", "NIL")
    date_formats: Tuple[str, ...] = ("%Y-%m-%d", "%Y/%m/%d")
    datetime_formats: Tuple[str, ...] = ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S")
    boolean_tokens: Tuple[str, ...] = ("true", "false")
    integer_max_digits: int = 18
    sample_values: int = 5
    include_sample_values: bool = False
    assumptions: Assumptions = field(default_factory=Assumptions)
