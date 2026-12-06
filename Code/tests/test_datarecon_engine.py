from __future__ import annotations

import json

import pandas as pd
import pytest

from datarecon.engine import reconcile_dataframes
from datarecon.exports import to_csv, to_json


def test_reconciles_identical_discrepant_and_one_sided_rows():
    a = pd.DataFrame([
        {"id": "1", "amount": "10", "name": "Ada"},
        {"id": "2", "amount": "20", "name": "Bo"},
    ])
    b = pd.DataFrame([
        {"id": "1", "amount": "10", "name": "Ada"},
        {"id": "2", "amount": "25", "name": "Bo"},
        {"id": "3", "amount": "30", "name": "Cy"},
    ])
    result = reconcile_dataframes(a, b, ["id"])
    assert (result.matched_count, result.identical_count, result.discrepant_count, result.only_in_b_count) == (2, 1, 1, 1)
    assert result.matched[1]["differences"] == [{"column": "amount", "value_a": "20", "value_b": "25"}]


def test_duplicate_keys_are_not_silently_matched():
    a = pd.DataFrame([{"id": "x", "v": "1"}, {"id": "x", "v": "2"}])
    b = pd.DataFrame([{"id": "x", "v": "1"}])
    result = reconcile_dataframes(a, b, ["id"])
    assert result.matched_count == 0
    assert result.duplicate_key_rows_a == 2
    assert len(result.duplicate_keys_a) == 1
    assert len(result.ambiguous_key_records_b) == 1
    assert result.only_in_b_count == 0


def test_null_keys_are_reported_not_matched():
    a = pd.DataFrame([{"id": "", "v": "1"}, {"id": "2", "v": "2"}])
    b = pd.DataFrame([{"id": "2", "v": "2"}])
    result = reconcile_dataframes(a, b, ["id"])
    assert result.null_key_rows_a == 1
    assert result.matched_count == 1
    assert result.matched[0]["row_a"] == 2
    assert result.matched[0]["row_b"] == 1


def test_key_whitespace_normalization_is_configurable():
    a = pd.DataFrame([{"id": " A ", "v": "same"}])
    b = pd.DataFrame([{"id": "A", "v": "same"}])
    assert reconcile_dataframes(a, b, ["id"], trim_whitespace=True).matched_count == 1
    assert reconcile_dataframes(a, b, ["id"], trim_whitespace=False).matched_count == 0


def test_requires_shared_key_columns():
    with pytest.raises(ValueError, match="Key column"):
        reconcile_dataframes(pd.DataFrame({"a": [1]}), pd.DataFrame({"b": [1]}), ["id"])


def test_duplicate_on_one_side_does_not_create_false_one_sided_record():
    a = pd.DataFrame([{"id": "dup", "v": "a"}, {"id": "dup", "v": "b"}])
    b = pd.DataFrame([{"id": "dup", "v": "a"}])
    result = reconcile_dataframes(a, b, ["id"])
    assert result.matched_count == 0
    assert result.only_in_a_count == 0
    assert result.only_in_b_count == 0
    assert result.duplicate_key_rows_a == 2
    assert result.ambiguous_counterpart_rows_b == 1


def test_export_contains_row_context_for_discrepancies_and_one_sided_rows():
    a = pd.DataFrame([{"id": "1", "v": "old"}, {"id": "2", "v": "only-a"}])
    b = pd.DataFrame([{"id": "1", "v": "new"}, {"id": "3", "v": "only-b"}])
    result = reconcile_dataframes(a, b, ["id"])
    csv_text = to_csv(result)
    assert '"old"' in csv_text and '"new"' in csv_text
    assert '"only-a"' in csv_text and '"only-b"' in csv_text
    assert "DISCREPANT," in csv_text
    assert '"only_in_a_count": 1' in to_json(result)


def test_composite_keys_are_supported_and_are_not_collapsed():
    a = pd.DataFrame([
        {"region": "N", "order_id": "1", "amount": "10"},
        {"region": "S", "order_id": "1", "amount": "20"},
    ])
    b = pd.DataFrame([
        {"region": "N", "order_id": "1", "amount": "10"},
        {"region": "S", "order_id": "1", "amount": "25"},
    ])
    result = reconcile_dataframes(a, b, ["region", "order_id"])
    assert result.matched_count == 2
    assert result.identical_count == 1
    assert result.discrepant_count == 1
    assert result.matched[0]["key"] == ["N", "1"]


def test_case_insensitive_key_and_value_normalization_are_independent():
    a = pd.DataFrame([{"id": "AbC", "status": "Paid"}])
    b = pd.DataFrame([{"id": "abc", "status": "paid"}])
    key_only = reconcile_dataframes(a, b, ["id"], case_insensitive_keys=True)
    assert key_only.matched_count == 1
    assert key_only.discrepant_count == 1
    both = reconcile_dataframes(a, b, ["id"], case_insensitive_keys=True, case_insensitive_values=True)
    assert both.identical_count == 1


def test_matched_row_numbers_are_one_based_data_record_ordinals():
    a = pd.DataFrame([{"id": "first", "v": "1"}, {"id": "second", "v": "2"}])
    b = pd.DataFrame([{"id": "second", "v": "2"}, {"id": "first", "v": "1"}])
    result = reconcile_dataframes(a, b, ["id"])
    rows = {tuple(item["key"]): (item["row_a"], item["row_b"]) for item in result.matched}
    assert rows[("first",)] == (1, 2)
    assert rows[("second",)] == (2, 1)


def test_all_rows_are_accounted_for_exactly_once_when_duplicates_and_nulls_exist():
    a = pd.DataFrame([
        {"id": "dup", "v": "a"}, {"id": "dup", "v": "b"},
        {"id": "blocked", "v": "c"}, {"id": "", "v": "d"},
        {"id": "only", "v": "e"}, {"id": "match", "v": "f"},
    ])
    b = pd.DataFrame([
        {"id": "dup", "v": "a"}, {"id": "blocked", "v": "g"},
        {"id": "blocked", "v": "h"}, {"id": "", "v": "i"},
        {"id": "other", "v": "j"}, {"id": "match", "v": "f"},
    ])
    result = reconcile_dataframes(a, b, ["id"])
    accounted_a = result.matched_count + result.only_in_a_count + result.duplicate_key_rows_a + result.null_key_rows_a + result.ambiguous_counterpart_rows_a
    accounted_b = result.matched_count + result.only_in_b_count + result.duplicate_key_rows_b + result.null_key_rows_b + result.ambiguous_counterpart_rows_b
    assert accounted_a == len(a)
    assert accounted_b == len(b)
    assert result.ambiguous_counterpart_rows_a == 1
    assert result.ambiguous_counterpart_rows_b == 1


def test_source_dataframes_are_not_mutated():
    a = pd.DataFrame([{"id": " A ", "v": "x"}])
    b = pd.DataFrame([{"id": "A", "v": "x"}])
    before_a, before_b = a.copy(deep=True), b.copy(deep=True)
    reconcile_dataframes(a, b, ["id"])
    pd.testing.assert_frame_equal(a, before_a)
    pd.testing.assert_frame_equal(b, before_b)


def test_at_least_one_compared_column_is_required():
    a = pd.DataFrame([{"id": "1"}])
    b = pd.DataFrame([{"id": "1"}])
    with pytest.raises(ValueError, match="compared column"):
        reconcile_dataframes(a, b, ["id"], compare_columns=[])


def test_duplicate_and_one_sided_result_order_is_deterministic():
    a = pd.DataFrame([{"id": "z", "v": "1"}, {"id": "a", "v": "1"}])
    b = pd.DataFrame([{"id": "x", "v": "1"}])
    result = reconcile_dataframes(a, b, ["id"])
    assert [item["key"] for item in result.only_in_a] == [["a"], ["z"]]
    assert [item["key"] for item in result.only_in_b] == [["x"]]
