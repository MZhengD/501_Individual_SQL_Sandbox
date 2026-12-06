"""Adapters that convert DataRecon and Pandas outputs into common predictions."""
from __future__ import annotations

from typing import Any, Dict, List

import pandas as pd

from datarecon.engine import reconcile_dataframes


def _is_null(value: Any) -> bool:
    if value is None:
        return True
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False


def _text(value: Any):
    return None if _is_null(value) else str(value)


def run_datarecon(a: pd.DataFrame, b: pd.DataFrame, metadata: dict) -> Dict[str, Any]:
    config = metadata["configuration"]
    result = reconcile_dataframes(
        a,
        b,
        metadata["key_columns"],
        compare_columns=metadata["compare_columns"],
        trim_whitespace=config["trim_whitespace"],
        case_insensitive_keys=config["case_insensitive_keys"],
        case_insensitive_values=config["case_insensitive_values"],
    )
    return {
        "matches": [
            {
                "row_a": item["row_a"],
                "row_b": item["row_b"],
                "status": item["status"],
                "differences": [difference["column"] for difference in item["differences"]],
            }
            for item in result.matched
        ],
        "only_in_a": [item["row_number"] for item in result.only_in_a],
        "only_in_b": [item["row_number"] for item in result.only_in_b],
        "duplicate_groups_a": [
            (tuple(item["key"]), tuple(item["row_numbers"])) for item in result.duplicate_keys_a
        ],
        "duplicate_groups_b": [
            (tuple(item["key"]), tuple(item["row_numbers"])) for item in result.duplicate_keys_b
        ],
        "missing_a": [item["row_number"] for item in result.null_key_records_a],
        "missing_b": [item["row_number"] for item in result.null_key_records_b],
        "ambiguous_a": [item["row_number"] for item in result.ambiguous_key_records_a],
        "ambiguous_b": [item["row_number"] for item in result.ambiguous_key_records_b],
        "summary": result.to_dict(),
    }


def run_pandas_outer_merge_baseline(a: pd.DataFrame, b: pd.DataFrame, metadata: dict) -> Dict[str, Any]:
    """A straightforward full outer pandas merge baseline.

    This baseline applies the same configured text normalization but deliberately
    does not quarantine duplicate or blank keys. pandas.merge's native many-to-many
    and null-to-null behavior is retained and measured, rather than silently corrected.
    """
    keys = metadata["key_columns"]
    compare_columns = metadata["compare_columns"]
    left = a.copy(deep=True)
    right = b.copy(deep=True)
    config = metadata["configuration"]
    trim = bool(config.get("trim_whitespace", True))
    key_casefold = bool(config.get("case_insensitive_keys", False))
    value_casefold = bool(config.get("case_insensitive_values", False))

    def normalize_column(series: pd.Series, *, for_key: bool, casefold: bool) -> pd.Series:
        def normalize(value):
            if pd.isna(value):
                return pd.NA
            text = str(value)
            if trim:
                text = text.strip()
            if casefold:
                text = text.casefold()
            # For keys, blank after configured trimming is a missing key. Pandas
            # outer merge then exhibits its documented null-to-null matching.
            if for_key and text == "":
                return pd.NA
            return text
        return series.map(normalize)

    for key in keys:
        left[key] = normalize_column(left[key], for_key=True, casefold=key_casefold)
        right[key] = normalize_column(right[key], for_key=True, casefold=key_casefold)
    for column in compare_columns:
        if column in left.columns and column not in keys:
            left[column] = normalize_column(left[column], for_key=False, casefold=value_casefold)
        if column in right.columns and column not in keys:
            right[column] = normalize_column(right[column], for_key=False, casefold=value_casefold)

    left["__row_a"] = range(1, len(left) + 1)
    right["__row_b"] = range(1, len(right) + 1)
    merged = pd.merge(left, right, on=keys, how="outer", indicator=True, suffixes=("_a", "_b"), sort=True)

    matches: List[dict] = []
    only_a: List[int] = []
    only_b: List[int] = []
    column_positions = {column: index for index, column in enumerate(merged.columns)}
    indicator_position = column_positions["_merge"]
    row_a_position = column_positions["__row_a"]
    row_b_position = column_positions["__row_b"]
    for values in merged.itertuples(index=False, name=None):
        indicator = values[indicator_position]
        if indicator == "left_only":
            only_a.append(int(values[row_a_position]))
        elif indicator == "right_only":
            only_b.append(int(values[row_b_position]))
        else:
            differences = []
            for column in compare_columns:
                value_a = _text(values[column_positions.get(f"{column}_a", column_positions.get(column))])
                value_b = _text(values[column_positions.get(f"{column}_b", column_positions.get(column))])
                if value_a != value_b:
                    differences.append(column)
            matches.append({
                "row_a": int(values[row_a_position]),
                "row_b": int(values[row_b_position]),
                "status": "DISCREPANT" if differences else "IDENTICAL",
                "differences": differences,
                "record_a": {column: _text(values[column_positions.get(f"{column}_a", column_positions.get(column))]) for column in a.columns},
                "record_b": {column: _text(values[column_positions.get(f"{column}_b", column_positions.get(column))]) for column in b.columns},
            })
    return {
        "matches": matches,
        "only_in_a": sorted(only_a),
        "only_in_b": sorted(only_b),
        "duplicate_groups_a": [],
        "duplicate_groups_b": [],
        "missing_a": [],
        "missing_b": [],
        "ambiguous_a": [],
        "ambiguous_b": [],
        "summary": {"baseline": "pandas.merge(how='outer', indicator=True)"},
    }
