"""Validate DataRecon benchmark files and independently defined Ground Truth.

This checker reads CSV and Ground Truth only; it does not call the DataRecon engine.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[2]
DATA_ROOT = ROOT / "Dataset" / "DataRecon_Benchmark"


def load_rows(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
        headers = list(reader.fieldnames or [])
    return headers, rows


def norm(value, trim=True, casefold=False):
    text = "" if value is None else str(value)
    if trim:
        text = text.strip()
    if casefold:
        text = text.casefold()
    return text


def validate_case(manifest_row: dict):
    path_a = ROOT / manifest_row["source_a"]
    path_b = ROOT / manifest_row["source_b"]
    gt_path = ROOT / manifest_row["ground_truth"]
    headers_a, rows_a = load_rows(path_a)
    headers_b, rows_b = load_rows(path_b)
    gt = json.loads(gt_path.read_text(encoding="utf-8"))
    if headers_a != headers_b:
        raise ValueError(f"Header mismatch: {manifest_row['case_id']}")
    if gt["source_a_rows"] != len(rows_a) or gt["source_b_rows"] != len(rows_b):
        raise ValueError(f"Row count mismatch: {manifest_row['case_id']}")

    config = gt["configuration"]
    keys = gt["key_columns"]
    trim = config["trim_whitespace"]
    casefold_keys = config["case_insensitive_keys"]
    casefold_values = config["case_insensitive_values"]
    compare_columns = gt["compare_columns"]
    accounted_a = Counter()
    accounted_b = Counter()

    for item in gt["expected_matches"]:
        ra = int(item["row_a"])
        rb = int(item["row_b"])
        if not (1 <= ra <= len(rows_a) and 1 <= rb <= len(rows_b)):
            raise ValueError(f"Match row reference out of range: {gt['case_id']}")
        row_a, row_b = rows_a[ra - 1], rows_b[rb - 1]
        key_a = [norm(row_a[k], trim=trim, casefold=casefold_keys) for k in keys]
        key_b = [norm(row_b[k], trim=trim, casefold=casefold_keys) for k in keys]
        if key_a != key_b or key_a != item["key"]:
            raise ValueError(f"Ground Truth key mismatch: {gt['case_id']} rows {ra}/{rb}")
        differences = []
        for column in compare_columns:
            value_a = norm(row_a[column], trim=trim, casefold=casefold_values)
            value_b = norm(row_b[column], trim=trim, casefold=casefold_values)
            if value_a != value_b:
                differences.append({"column": column, "value_a": value_a, "value_b": value_b})
        expected_differences = item.get("differences", [])
        if differences != expected_differences:
            raise ValueError(f"Ground Truth field-difference mismatch: {gt['case_id']} rows {ra}/{rb}")
        expected_status = "DISCREPANT" if differences else "IDENTICAL"
        if item["status"] != expected_status:
            raise ValueError(f"Ground Truth status mismatch: {gt['case_id']} rows {ra}/{rb}")
        accounted_a[ra] += 1
        accounted_b[rb] += 1

    for row_number in gt["expected_only_in_a"]:
        accounted_a[int(row_number)] += 1
    for row_number in gt["expected_only_in_b"]:
        accounted_b[int(row_number)] += 1
    for row_number in gt["expected_missing_keys_a"]:
        accounted_a[int(row_number)] += 1
        if any(norm(rows_a[int(row_number) - 1][key], trim=trim, casefold=casefold_keys) for key in keys):
            raise ValueError(f"Expected missing key is nonblank in {gt['case_id']} A row {row_number}")
    for row_number in gt["expected_missing_keys_b"]:
        accounted_b[int(row_number)] += 1
        if any(norm(rows_b[int(row_number) - 1][key], trim=trim, casefold=casefold_keys) for key in keys):
            raise ValueError(f"Expected missing key is nonblank in {gt['case_id']} B row {row_number}")
    for group in gt["expected_duplicate_groups_a"]:
        row_numbers = [int(n) for n in group["row_numbers"]]
        if len(row_numbers) < 2:
            raise ValueError(f"Duplicate group A has fewer than two rows: {gt['case_id']}")
        for row_number in row_numbers:
            actual_key = [norm(rows_a[row_number - 1][key], trim=trim, casefold=casefold_keys) for key in keys]
            if actual_key != group["key"]:
                raise ValueError(f"Duplicate key mismatch in A: {gt['case_id']} row {row_number}")
            accounted_a[row_number] += 1
    for group in gt["expected_duplicate_groups_b"]:
        row_numbers = [int(n) for n in group["row_numbers"]]
        if len(row_numbers) < 2:
            raise ValueError(f"Duplicate group B has fewer than two rows: {gt['case_id']}")
        for row_number in row_numbers:
            actual_key = [norm(rows_b[row_number - 1][key], trim=trim, casefold=casefold_keys) for key in keys]
            if actual_key != group["key"]:
                raise ValueError(f"Duplicate key mismatch in B: {gt['case_id']} row {row_number}")
            accounted_b[row_number] += 1
    for row_number in gt["expected_ambiguous_a"]:
        accounted_a[int(row_number)] += 1
    for row_number in gt["expected_ambiguous_b"]:
        accounted_b[int(row_number)] += 1

    if set(accounted_a) != set(range(1, len(rows_a) + 1)) or any(count != 1 for count in accounted_a.values()):
        raise ValueError(f"Source A row coverage is not exactly once: {gt['case_id']}")
    if set(accounted_b) != set(range(1, len(rows_b) + 1)) or any(count != 1 for count in accounted_b.values()):
        raise ValueError(f"Source B row coverage is not exactly once: {gt['case_id']}")


    # Reconstruct key buckets independently to validate that the expected
    # matched/one-sided/duplicate/missing/ambiguous partitions are complete.
    def key_buckets(rows):
        buckets = {}
        missing = set()
        for row_number, source_row in enumerate(rows, start=1):
            key = tuple(norm(source_row[key], trim=trim, casefold=casefold_keys) for key in keys)
            if any(part == "" for part in key):
                missing.add(row_number)
            else:
                buckets.setdefault(key, []).append(row_number)
        return buckets, missing

    buckets_a, actual_missing_a = key_buckets(rows_a)
    buckets_b, actual_missing_b = key_buckets(rows_b)
    actual_dups_a = {(key, tuple(nums)) for key, nums in buckets_a.items() if len(nums) > 1}
    actual_dups_b = {(key, tuple(nums)) for key, nums in buckets_b.items() if len(nums) > 1}
    expected_dups_a = {(tuple(group["key"]), tuple(int(n) for n in group["row_numbers"])) for group in gt["expected_duplicate_groups_a"]}
    expected_dups_b = {(tuple(group["key"]), tuple(int(n) for n in group["row_numbers"])) for group in gt["expected_duplicate_groups_b"]}
    if actual_dups_a != expected_dups_a or actual_dups_b != expected_dups_b:
        raise ValueError(f"Duplicate-group partition mismatch: {gt['case_id']}")
    if actual_missing_a != {int(n) for n in gt["expected_missing_keys_a"]}:
        raise ValueError(f"Missing-key partition mismatch in A: {gt['case_id']}")
    if actual_missing_b != {int(n) for n in gt["expected_missing_keys_b"]}:
        raise ValueError(f"Missing-key partition mismatch in B: {gt['case_id']}")

    expected_match_map = {
        tuple(item["key"]): (int(item["row_a"]), int(item["row_b"]))
        for item in gt["expected_matches"]
    }
    expected_only_a = {int(n) for n in gt["expected_only_in_a"]}
    expected_only_b = {int(n) for n in gt["expected_only_in_b"]}
    expected_ambiguous_a = {int(n) for n in gt["expected_ambiguous_a"]}
    expected_ambiguous_b = {int(n) for n in gt["expected_ambiguous_b"]}
    actual_pairs = {}
    actual_only_a = set()
    actual_only_b = set()
    actual_ambiguous_a = set()
    actual_ambiguous_b = set()
    all_keys = set(buckets_a) | set(buckets_b)
    for key in all_keys:
        a_rows_for_key = buckets_a.get(key, [])
        b_rows_for_key = buckets_b.get(key, [])
        if len(a_rows_for_key) > 1 or len(b_rows_for_key) > 1:
            if len(a_rows_for_key) == 1 and len(b_rows_for_key) > 1:
                actual_ambiguous_a.add(a_rows_for_key[0])
            if len(b_rows_for_key) == 1 and len(a_rows_for_key) > 1:
                actual_ambiguous_b.add(b_rows_for_key[0])
            continue
        if len(a_rows_for_key) == 1 and len(b_rows_for_key) == 1:
            actual_pairs[key] = (a_rows_for_key[0], b_rows_for_key[0])
        elif len(a_rows_for_key) == 1:
            actual_only_a.add(a_rows_for_key[0])
        elif len(b_rows_for_key) == 1:
            actual_only_b.add(b_rows_for_key[0])
    if actual_pairs != expected_match_map:
        raise ValueError(f"Unique-key match partition mismatch: {gt['case_id']}")
    if actual_only_a != expected_only_a or actual_only_b != expected_only_b:
        raise ValueError(f"One-sided row partition mismatch: {gt['case_id']}")
    if actual_ambiguous_a != expected_ambiguous_a or actual_ambiguous_b != expected_ambiguous_b:
        raise ValueError(f"Ambiguous counterpart partition mismatch: {gt['case_id']}")

    return len(rows_a), len(rows_b)


def main():
    manifest_path = DATA_ROOT / "Metadata" / "manifest.csv"
    with manifest_path.open(encoding="utf-8", newline="") as handle:
        manifest = list(csv.DictReader(handle))
    seen = set()
    categories = Counter()
    total_a = total_b = checks = 0
    for row in manifest:
        if row["case_id"] in seen:
            raise SystemExit(f"Duplicate case_id: {row['case_id']}")
        seen.add(row["case_id"])
        count_a, count_b = validate_case(row)
        total_a += count_a
        total_b += count_b
        categories[row["category"]] += 1
        checks += 8
    if len(manifest) != 60:
        raise SystemExit(f"Expected 60 cases, found {len(manifest)}")
    print(f"cases={len(manifest)} categories={dict(categories)}")
    print(f"source_a_records={total_a} source_b_records={total_b} validation_checks={checks}")
    print("ground_truth_independent_structure_check=PASS")


if __name__ == "__main__":
    main()
