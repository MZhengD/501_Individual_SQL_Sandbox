"""Data structures returned by the CSV validator."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

import pandas as pd

from .config import Assumptions


@dataclass(frozen=True)
class CsvMetadata:
    """Metadata collected while reading a CSV file."""

    encoding: str
    delimiter: str
    has_header: bool
    row_count: int
    column_count: int
    header: List[str]
    file_size_bytes: int
    null_tokens: List[str]


@dataclass(frozen=True)
class ValidationError:
    """A blocking validation error."""

    code: str
    message: str
    row: Optional[int] = None
    column: Optional[str] = None
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ValidationWarning:
    """A non-blocking validation warning."""

    code: str
    message: str
    row: Optional[int] = None
    column: Optional[str] = None
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ValidationResult:
    """Result of validating one CSV source."""

    ok: bool
    source_name: str
    metadata: Optional[CsvMetadata]
    dataframe: Optional[pd.DataFrame]
    errors: List[ValidationError]
    warnings: List[ValidationWarning]


class FieldType(str, Enum):
    """Lexical field types inferred from non-null CSV values."""

    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    DATE = "date"
    DATETIME = "datetime"
    STRING = "string"
    EMPTY = "empty"
    MIXED = "mixed"


@dataclass(frozen=True)
class SchemaField:
    """Schema information for one CSV column."""

    name: str
    ordinal: int
    inferred_type: FieldType
    null_count: int
    null_ratio: float
    non_null_count: int
    row_count: int
    sample_values: List[str] = field(default_factory=list)
    type_evidence: Dict[str, int] = field(default_factory=dict)
    mixed_types: List[str] = field(default_factory=list)
    is_ambiguous: bool = False
    warnings: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class SchemaSummary:
    """Schema summary for one validated CSV file."""

    schema_version: str
    source_name: str
    row_count: int
    column_count: int
    fields: List[SchemaField]
    encoding: str
    delimiter: str
    has_header: bool
    null_tokens: List[str]
    validation_warnings: List[str]
    fingerprint: str


class ChangeType(str, Enum):
    """Kinds of schema changes detected between two versions."""

    ADDED_FIELD = "added_field"
    REMOVED_FIELD = "removed_field"
    TYPE_CHANGED = "type_changed"
    NULL_RATIO_INCREASED = "null_ratio_increased"
    ORDER_CHANGED = "order_changed"
    RENAME_SUSPECTED = "rename_suspected"
    NO_CHANGE = "no_change"


@dataclass(frozen=True)
class Change:
    """One structured schema difference between old and new versions."""

    change_id: str
    change_type: ChangeType
    field_name: Optional[str]
    related_field: Optional[str]
    old_value: Optional[Any]
    new_value: Optional[Any]
    details: Dict[str, Any] = field(default_factory=dict)
    evidence: List[str] = field(default_factory=list)
    detected_by: str = "B2"


@dataclass(frozen=True)
class RuleHit:
    """One compatibility rule hit for one or more changes."""

    rule_id: str
    status: str
    message: str
    assumptions_used: Dict[str, Any] = field(default_factory=dict)
    field_name: Optional[str] = None


@dataclass(frozen=True)
class CompatibilityResult:
    """Result of applying the frozen compatibility policy."""

    status: str
    rule_hits: List[RuleHit]
    assumptions: Assumptions
    summary: str
    requires_human_review: bool
