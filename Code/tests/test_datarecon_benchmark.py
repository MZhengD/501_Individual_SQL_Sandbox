from __future__ import annotations

import pandas as pd

from benchmarks.evaluation import evaluate_case, prf
from benchmarks.predictions import run_datarecon, run_pandas_outer_merge_baseline


def test_precision_recall_f1_counts_are_correct():
    metrics = prf({"a", "b", "c"}, {"a", "b", "x"})
    assert metrics["tp"] == 2
    assert metrics["fp"] == 1
    assert metrics["fn"] == 1
    assert metrics["precision"] == 2 / 3
    assert metrics["recall"] == 2 / 3
    assert metrics["f1"] == 2 / 3


def test_datarecon_and_pandas_baseline_use_same_inputs_but_expose_duplicate_risk():
    a = pd.DataFrame([
        {"id": "1", "value": "A"},
        {"id": "2", "value": "B"},
        {"id": "2", "value": "B-duplicate"},
    ])
    b = pd.DataFrame([
        {"id": "1", "value": "A"},
        {"id": "2", "value": "B"},
    ])
    metadata = {
        "case_id": "TEST-001",
        "key_columns": ["id"],
        "compare_columns": ["value"],
        "configuration": {
            "trim_whitespace": True,
            "case_insensitive_keys": False,
            "case_insensitive_values": False,
        },
    }
    datarecon = run_datarecon(a, b, metadata)
    pandas_result = run_pandas_outer_merge_baseline(a, b, metadata)
    assert datarecon["matches"] == [{"row_a": 1, "row_b": 1, "status": "IDENTICAL", "differences": []}]
    assert datarecon["duplicate_groups_a"] == [(('2',), (2, 3))]
    assert datarecon["ambiguous_b"] == [2]
    assert len(pandas_result["matches"]) == 3  # direct outer merge creates a many-to-many-style duplicate pairing


def test_case_evaluation_detects_false_automatic_matches():
    ground_truth = {
        "case_id": "T-1", "category": "duplicate",
        "expected_matches": [{"row_a": 1, "row_b": 1, "status": "IDENTICAL", "differences": []}],
        "expected_only_in_a": [], "expected_only_in_b": [],
        "expected_duplicate_groups_a": [{"key": ["2"], "row_numbers": [2, 3]}],
        "expected_duplicate_groups_b": [],
        "expected_missing_keys_a": [], "expected_missing_keys_b": [],
        "expected_ambiguous_a": [], "expected_ambiguous_b": [2],
    }
    prediction = {
        "matches": [
            {"row_a": 1, "row_b": 1, "status": "IDENTICAL", "differences": []},
            {"row_a": 2, "row_b": 2, "status": "IDENTICAL", "differences": []},
        ],
        "only_in_a": [], "only_in_b": [],
        "duplicate_groups_a": [], "duplicate_groups_b": [],
        "missing_a": [], "missing_b": [], "ambiguous_a": [], "ambiguous_b": [],
    }
    result = evaluate_case(ground_truth, prediction)
    assert result["pair_matching"]["fp"] == 1
    assert result["false_automatic_match_rate"] == 0.5
    assert result["exact_case_correct"] is False
