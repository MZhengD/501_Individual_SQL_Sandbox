"""Metric calculations for record-level reconciliation benchmark outputs."""
from __future__ import annotations

from typing import Iterable, Set, Tuple


def prf(expected: Set, predicted: Set) -> dict:
    tp = len(expected & predicted)
    fp = len(predicted - expected)
    fn = len(expected - predicted)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "precision": precision, "recall": recall, "f1": f1}


def _set_rows(items: Iterable[int]) -> Set[int]:
    return {int(item) for item in items}


def _duplicate_set(items: Iterable[dict]) -> Set[Tuple[Tuple[str, ...], Tuple[int, ...]]]:
    return {
        (tuple(item["key"]), tuple(int(row) for row in item["row_numbers"]))
        for item in items
    }


def evaluate_case(ground_truth: dict, prediction: dict) -> dict:
    expected_matches = {
        (int(item["row_a"]), int(item["row_b"])) for item in ground_truth["expected_matches"]
    }
    predicted_matches = {
        (int(item["row_a"]), int(item["row_b"])) for item in prediction["matches"]
    }
    pair_metrics = prf(expected_matches, predicted_matches)

    expected_discrepant = {
        (int(item["row_a"]), int(item["row_b"]))
        for item in ground_truth["expected_matches"] if item["status"] == "DISCREPANT"
    }
    predicted_discrepant = {
        (int(item["row_a"]), int(item["row_b"]))
        for item in prediction["matches"] if item["status"] == "DISCREPANT"
    }

    expected_only_a = _set_rows(ground_truth["expected_only_in_a"])
    expected_only_b = _set_rows(ground_truth["expected_only_in_b"])
    expected_duplicate_a = _duplicate_set(ground_truth["expected_duplicate_groups_a"])
    expected_duplicate_b = _duplicate_set(ground_truth["expected_duplicate_groups_b"])
    expected_missing_a = _set_rows(ground_truth["expected_missing_keys_a"])
    expected_missing_b = _set_rows(ground_truth["expected_missing_keys_b"])
    expected_ambiguous_a = _set_rows(ground_truth["expected_ambiguous_a"])
    expected_ambiguous_b = _set_rows(ground_truth["expected_ambiguous_b"])

    predicted_only_a = _set_rows(prediction["only_in_a"])
    predicted_only_b = _set_rows(prediction["only_in_b"])
    predicted_duplicate_a = set(prediction["duplicate_groups_a"])
    predicted_duplicate_b = set(prediction["duplicate_groups_b"])
    predicted_missing_a = _set_rows(prediction["missing_a"])
    predicted_missing_b = _set_rows(prediction["missing_b"])
    predicted_ambiguous_a = _set_rows(prediction["ambiguous_a"])
    predicted_ambiguous_b = _set_rows(prediction["ambiguous_b"])

    discrepant_metrics = prf(expected_discrepant, predicted_discrepant)
    only_a_metrics = prf(expected_only_a, predicted_only_a)
    only_b_metrics = prf(expected_only_b, predicted_only_b)
    duplicate_a_metrics = prf(expected_duplicate_a, predicted_duplicate_a)
    duplicate_b_metrics = prf(expected_duplicate_b, predicted_duplicate_b)
    missing_a_metrics = prf(expected_missing_a, predicted_missing_a)
    missing_b_metrics = prf(expected_missing_b, predicted_missing_b)
    ambiguous_a_metrics = prf(expected_ambiguous_a, predicted_ambiguous_a)
    ambiguous_b_metrics = prf(expected_ambiguous_b, predicted_ambiguous_b)

    expected_status = {
        (int(item["row_a"]), int(item["row_b"])): item["status"]
        for item in ground_truth["expected_matches"]
    }
    predicted_status = {
        (int(item["row_a"]), int(item["row_b"])): item["status"]
        for item in prediction["matches"]
    }
    status_correct = sum(1 for pair, status in expected_status.items() if predicted_status.get(pair) == status)
    status_accuracy = status_correct / len(expected_status) if expected_status else 1.0
    false_auto_match_rate = (len(predicted_matches - expected_matches) / len(predicted_matches)) if predicted_matches else 0.0

    exact = (
        expected_matches == predicted_matches
        and expected_only_a == predicted_only_a
        and expected_only_b == predicted_only_b
        and expected_duplicate_a == predicted_duplicate_a
        and expected_duplicate_b == predicted_duplicate_b
        and expected_missing_a == predicted_missing_a
        and expected_missing_b == predicted_missing_b
        and expected_ambiguous_a == predicted_ambiguous_a
        and expected_ambiguous_b == predicted_ambiguous_b
        and expected_status == predicted_status
    )

    return {
        "case_id": ground_truth["case_id"],
        "category": ground_truth["category"],
        "pair_matching": pair_metrics,
        "discrepant_pair_detection": discrepant_metrics,
        "only_in_a_detection": only_a_metrics,
        "only_in_b_detection": only_b_metrics,
        "duplicate_group_a_detection": duplicate_a_metrics,
        "duplicate_group_b_detection": duplicate_b_metrics,
        "missing_key_a_detection": missing_a_metrics,
        "missing_key_b_detection": missing_b_metrics,
        "ambiguous_counterpart_a_detection": ambiguous_a_metrics,
        "ambiguous_counterpart_b_detection": ambiguous_b_metrics,
        "matched_status_accuracy": status_accuracy,
        "false_automatic_match_rate": false_auto_match_rate,
        "exact_case_correct": bool(exact),
        "expected_match_pairs": len(expected_matches),
        "predicted_match_pairs": len(predicted_matches),
    }


def aggregate_case_metrics(results: list[dict], method: str) -> dict:
    def aggregate(metric_name: str) -> dict:
        tp = sum(item[metric_name]["tp"] for item in results)
        fp = sum(item[metric_name]["fp"] for item in results)
        fn = sum(item[metric_name]["fn"] for item in results)
        return prf_from_counts(tp, fp, fn)

    false_pairs = sum(
        item["pair_matching"]["fp"] for item in results
    )
    predicted_pairs = sum(item["predicted_match_pairs"] for item in results)
    return {
        "method": method,
        "case_count": len(results),
        "pair_matching": aggregate("pair_matching"),
        "discrepant_pair_detection": aggregate("discrepant_pair_detection"),
        "only_in_a_detection": aggregate("only_in_a_detection"),
        "only_in_b_detection": aggregate("only_in_b_detection"),
        "duplicate_group_a_detection": aggregate("duplicate_group_a_detection"),
        "duplicate_group_b_detection": aggregate("duplicate_group_b_detection"),
        "missing_key_a_detection": aggregate("missing_key_a_detection"),
        "missing_key_b_detection": aggregate("missing_key_b_detection"),
        "ambiguous_counterpart_a_detection": aggregate("ambiguous_counterpart_a_detection"),
        "ambiguous_counterpart_b_detection": aggregate("ambiguous_counterpart_b_detection"),
        "matched_status_accuracy": sum(item["matched_status_accuracy"] for item in results) / len(results),
        "false_automatic_match_rate": false_pairs / predicted_pairs if predicted_pairs else 0.0,
        "exact_case_accuracy": sum(item["exact_case_correct"] for item in results) / len(results),
    }


def prf_from_counts(tp: int, fp: int, fn: int) -> dict:
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "precision": precision, "recall": recall, "f1": f1}
