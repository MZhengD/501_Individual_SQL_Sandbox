"""Deterministic record-level reconciliation for two tabular sources.

The engine performs exact key matching after explicitly selected normalization.
Duplicate and missing keys are never guessed or silently paired.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Sequence, Tuple

import pandas as pd


@dataclass
class ReconciliationResult:
    source_a_name: str
    source_b_name: str
    key_columns: List[str]
    compared_columns: List[str]
    source_a_rows: int
    source_b_rows: int
    matched_count: int
    identical_count: int
    discrepant_count: int
    only_in_a_count: int
    only_in_b_count: int
    duplicate_key_rows_a: int
    duplicate_key_rows_b: int
    null_key_rows_a: int
    null_key_rows_b: int
    ambiguous_counterpart_rows_a: int
    ambiguous_counterpart_rows_b: int
    matched: List[Dict[str, Any]]
    only_in_a: List[Dict[str, Any]]
    only_in_b: List[Dict[str, Any]]
    duplicate_keys_a: List[Dict[str, Any]]
    duplicate_keys_b: List[Dict[str, Any]]
    null_key_records_a: List[Dict[str, Any]]
    null_key_records_b: List[Dict[str, Any]]
    ambiguous_key_records_a: List[Dict[str, Any]]
    ambiguous_key_records_b: List[Dict[str, Any]]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _is_null(value: Any) -> bool:
    if value is None:
        return True
    try:
        result = pd.isna(value)
        return bool(result) if not hasattr(result, "__len__") else False
    except (TypeError, ValueError):
        return False


def _normalise(value: Any, *, trim: bool, casefold: bool) -> Any:
    if _is_null(value):
        return None
    text = str(value)
    if trim:
        text = text.strip()
    if casefold:
        text = text.casefold()
    return text


def _record_from_values(columns, values) -> Dict[str, Any]:
    return {str(column): (None if _is_null(value) else str(value)) for column, value in zip(columns, values)}


def _key_sort(key: Tuple[Any, ...]) -> Tuple[str, ...]:
    return tuple(str(value) for value in key)


def reconcile_dataframes(
    source_a: pd.DataFrame,
    source_b: pd.DataFrame,
    key_columns: Sequence[str],
    *,
    compare_columns: Sequence[str] | None = None,
    source_a_name: str = "Source A",
    source_b_name: str = "Source B",
    trim_whitespace: bool = True,
    case_insensitive_keys: bool = False,
    case_insensitive_values: bool = False,
) -> ReconciliationResult:
    """Reconcile two DataFrames by unique, nonblank keys.

    Row references are 1-based data-record ordinals. Headers and blank physical
    lines are not counted; quoted newlines remain part of one logical record.
    """
    if not isinstance(source_a, pd.DataFrame) or not isinstance(source_b, pd.DataFrame):
        raise TypeError("Both sources must be pandas DataFrames.")

    keys = list(dict.fromkeys(str(column) for column in key_columns))
    if not keys:
        raise ValueError("At least one key column is required.")

    for column in keys:
        if column not in source_a.columns or column not in source_b.columns:
            raise ValueError(f"Key column {column!r} must exist in both sources.")

    common_non_key = [
        str(column)
        for column in source_a.columns
        if column in source_b.columns and column not in keys
    ]
    compare = list(
        dict.fromkeys(
            str(column)
            for column in (compare_columns if compare_columns is not None else common_non_key)
        )
    )
    if not compare:
        raise ValueError("At least one compared column is required.")
    for column in compare:
        if column not in source_a.columns or column not in source_b.columns:
            raise ValueError(f"Compared column {column!r} must exist in both sources.")

    def index_rows(dataframe: pd.DataFrame):
        buckets: Dict[Tuple[Any, ...], List[int]] = {}
        null_rows: List[Dict[str, Any]] = []
        columns = list(dataframe.columns)
        column_positions = {column: index for index, column in enumerate(columns)}
        key_positions = [column_positions[column] for column in keys]
        values_by_position = list(dataframe.itertuples(index=False, name=None))
        records_by_position = [
            _record_from_values(columns, values) for values in values_by_position
        ]

        for position, values in enumerate(values_by_position):
            key = tuple(
                _normalise(values[column_position], trim=trim_whitespace, casefold=case_insensitive_keys)
                for column_position in key_positions
            )
            if any(part is None or part == "" for part in key):
                null_rows.append({"row_number": position + 1, "record": records_by_position[position]})
            else:
                buckets.setdefault(key, []).append(position)

        duplicates: List[Dict[str, Any]] = []
        unique: Dict[Tuple[Any, ...], int] = {}
        for key, positions in buckets.items():
            if len(positions) > 1:
                duplicates.append(
                    {
                        "key": [str(value) for value in key],
                        "row_numbers": [position + 1 for position in positions],
                        "records": [records_by_position[position] for position in positions],
                    }
                )
            else:
                unique[key] = positions[0]
        duplicates.sort(key=lambda item: tuple(item["key"]))
        null_rows.sort(key=lambda item: item["row_number"])
        return unique, duplicates, null_rows, values_by_position, records_by_position, column_positions

    a_index, duplicate_a, null_a, a_values, a_records, a_columns = index_rows(source_a)
    b_index, duplicate_b, null_b, b_values, b_records, b_columns = index_rows(source_b)

    matched: List[Dict[str, Any]] = []
    only_a: List[Dict[str, Any]] = []
    only_b: List[Dict[str, Any]] = []
    ambiguous_a: List[Dict[str, Any]] = []
    ambiguous_b: List[Dict[str, Any]] = []
    identical_count = 0
    discrepant_count = 0

    duplicate_keys_a = {tuple(item["key"]) for item in duplicate_a}
    duplicate_keys_b = {tuple(item["key"]) for item in duplicate_b}
    ambiguous_keys = duplicate_keys_a | duplicate_keys_b

    for key in sorted(set(a_index) & set(b_index), key=_key_sort):
        position_a = a_index[key]
        position_b = b_index[key]
        values_a = a_values[position_a]
        values_b = b_values[position_b]
        record_a = a_records[position_a]
        record_b = b_records[position_b]
        differences = []
        for column in compare:
            value_a = _normalise(values_a[a_columns[column]], trim=trim_whitespace, casefold=case_insensitive_values)
            value_b = _normalise(values_b[b_columns[column]], trim=trim_whitespace, casefold=case_insensitive_values)
            if value_a != value_b:
                differences.append(
                    {
                        "column": column,
                        "value_a": None if value_a is None else str(value_a),
                        "value_b": None if value_b is None else str(value_b),
                    }
                )
        status = "DISCREPANT" if differences else "IDENTICAL"
        if differences:
            discrepant_count += 1
        else:
            identical_count += 1
        matched.append(
            {
                "key": [str(value) for value in key],
                "row_a": position_a + 1,
                "row_b": position_b + 1,
                "status": status,
                "differences": differences,
                "record_a": record_a,
                "record_b": record_b,
            }
        )

    # A unique row whose counterpart is duplicated must not be called one-sided.
    # Keep it visible as an ambiguous counterpart so every input row is accounted for.
    for key, position in a_index.items():
        if key in duplicate_keys_b:
            ambiguous_a.append(
                {
                    "key": [str(value) for value in key],
                    "row_number": position + 1,
                    "record": a_records[position],
                    "reason": "Counterpart key is duplicated in Source B; automatic pairing is unsafe.",
                }
            )
        elif key not in b_index and key not in ambiguous_keys:
            only_a.append(
                {"key": [str(value) for value in key], "row_number": position + 1,
                 "record": a_records[position]}
            )

    for key, position in b_index.items():
        if key in duplicate_keys_a:
            ambiguous_b.append(
                {
                    "key": [str(value) for value in key],
                    "row_number": position + 1,
                    "record": b_records[position],
                    "reason": "Counterpart key is duplicated in Source A; automatic pairing is unsafe.",
                }
            )
        elif key not in a_index and key not in ambiguous_keys:
            only_b.append(
                {"key": [str(value) for value in key], "row_number": position + 1,
                 "record": b_records[position]}
            )

    matched.sort(key=lambda item: tuple(item["key"]))
    only_a.sort(key=lambda item: (tuple(item["key"]), item["row_number"]))
    only_b.sort(key=lambda item: (tuple(item["key"]), item["row_number"]))
    ambiguous_a.sort(key=lambda item: (tuple(item["key"]), item["row_number"]))
    ambiguous_b.sort(key=lambda item: (tuple(item["key"]), item["row_number"]))

    result = ReconciliationResult(
        source_a_name=source_a_name,
        source_b_name=source_b_name,
        key_columns=keys,
        compared_columns=compare,
        source_a_rows=len(source_a),
        source_b_rows=len(source_b),
        matched_count=len(matched),
        identical_count=identical_count,
        discrepant_count=discrepant_count,
        only_in_a_count=len(only_a),
        only_in_b_count=len(only_b),
        duplicate_key_rows_a=sum(len(item["row_numbers"]) for item in duplicate_a),
        duplicate_key_rows_b=sum(len(item["row_numbers"]) for item in duplicate_b),
        null_key_rows_a=len(null_a),
        null_key_rows_b=len(null_b),
        ambiguous_counterpart_rows_a=len(ambiguous_a),
        ambiguous_counterpart_rows_b=len(ambiguous_b),
        matched=matched,
        only_in_a=only_a,
        only_in_b=only_b,
        duplicate_keys_a=duplicate_a,
        duplicate_keys_b=duplicate_b,
        null_key_records_a=null_a,
        null_key_records_b=null_b,
        ambiguous_key_records_a=ambiguous_a,
        ambiguous_key_records_b=ambiguous_b,
    )

    # Conservation checks catch silent row loss or double classification.
    accounted_a = (
        result.matched_count + result.only_in_a_count + result.duplicate_key_rows_a
        + result.null_key_rows_a + result.ambiguous_counterpart_rows_a
    )
    accounted_b = (
        result.matched_count + result.only_in_b_count + result.duplicate_key_rows_b
        + result.null_key_rows_b + result.ambiguous_counterpart_rows_b
    )
    if accounted_a != result.source_a_rows or accounted_b != result.source_b_rows:
        raise RuntimeError(
            "Internal reconciliation accounting error: input records were not classified exactly once."
        )
    return result
