"""Generate a deterministic synthetic DataRecon benchmark and independent Ground Truth.

Ground Truth is assembled from the scenario specification while records are generated.
This script does not import or call the DataRecon engine or evaluation code.
"""
from __future__ import annotations

import csv
import hashlib
import json
import random
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
DATA_ROOT = ROOT / "Dataset" / "DataRecon_Benchmark"
SEED = 20261116
CATEGORIES = [
    "exact_match",
    "field_discrepancy",
    "only_in_a",
    "only_in_b",
    "duplicate_in_a",
    "duplicate_in_b",
    "duplicate_in_both",
    "missing_key",
    "composite_key",
    "normalization",
]
FIELDS = ["order_id", "line_id", "customer", "amount", "status"]


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _add(rows: list[dict[str, Any]], record: dict[str, Any]) -> int:
    rows.append({field: record.get(field, "") for field in FIELDS})
    return len(rows)  # 1-based data-record ordinal; header excluded.


def build_case(category: str, variant: int, rng: random.Random):
    source_a: list[dict[str, Any]] = []
    source_b: list[dict[str, Any]] = []
    expected = {
        "expected_matches": [],
        "expected_only_in_a": [],
        "expected_only_in_b": [],
        "expected_duplicate_groups_a": [],
        "expected_duplicate_groups_b": [],
        "expected_missing_keys_a": [],
        "expected_missing_keys_b": [],
        "expected_ambiguous_a": [],
        "expected_ambiguous_b": [],
    }
    key_columns = ["order_id"]
    config = {
        "trim_whitespace": True,
        "case_insensitive_keys": False,
        "case_insensitive_values": False,
    }

    base_ids = [f"ORD-{variant:02d}-{index:03d}" for index in range(1, 11)]
    base_records = []
    for index, key in enumerate(base_ids, start=1):
        base_records.append({
            "order_id": key,
            "line_id": "1",
            "customer": f"Customer {index:02d}",
            "amount": f"{100 + index * 7 + variant}.00",
            "status": "PAID" if index % 2 else "PENDING",
        })

    # Create the stable base records and record the independently known row pairs.
    for record in base_records:
        row_a = _add(source_a, record)
        row_b = _add(source_b, dict(record))
        expected["expected_matches"].append({
            "row_a": row_a,
            "row_b": row_b,
            "key": [record["order_id"]],
            "status": "IDENTICAL",
            "differences": [],
        })

    if category == "field_discrepancy":
        target = expected["expected_matches"][variant % len(base_ids)]
        row_b = source_b[target["row_b"] - 1]
        old = row_b["amount"]
        row_b["amount"] = f"{float(old) + 13.0:.2f}"
        target["status"] = "DISCREPANT"
        target["differences"] = [{"column": "amount", "value_a": old, "value_b": row_b["amount"]}]

    elif category == "only_in_a":
        record = {
            "order_id": f"A-ONLY-{variant:02d}", "line_id": "1",
            "customer": "A only", "amount": "41.00", "status": "OPEN",
        }
        expected["expected_only_in_a"].append(_add(source_a, record))

    elif category == "only_in_b":
        record = {
            "order_id": f"B-ONLY-{variant:02d}", "line_id": "1",
            "customer": "B only", "amount": "42.00", "status": "OPEN",
        }
        expected["expected_only_in_b"].append(_add(source_b, record))

    elif category == "duplicate_in_a":
        key = base_ids[variant % len(base_ids)]
        dup = dict(base_records[variant % len(base_ids)])
        dup["customer"] = f"Duplicate row {variant}"
        dup_row = _add(source_a, dup)
        original_row = next(item["row_a"] for item in expected["expected_matches"] if item["key"] == [key])
        expected["expected_duplicate_groups_a"].append({"key": [key], "row_numbers": [original_row, dup_row]})
        expected["expected_matches"] = [item for item in expected["expected_matches"] if item["key"] != [key]]
        target_b = next(item["row_b"] for item in expected["expected_matches"] if item["key"] == [key]) if any(item["key"] == [key] for item in expected["expected_matches"]) else next(i + 1 for i, row in enumerate(source_b) if row["order_id"] == key)
        expected["expected_ambiguous_b"].append(target_b)

    elif category == "duplicate_in_b":
        key = base_ids[variant % len(base_ids)]
        dup = dict(base_records[variant % len(base_ids)])
        dup["status"] = "DUPLICATE"
        dup_row = _add(source_b, dup)
        original_row = next(item["row_b"] for item in expected["expected_matches"] if item["key"] == [key])
        expected["expected_duplicate_groups_b"].append({"key": [key], "row_numbers": [original_row, dup_row]})
        expected["expected_matches"] = [item for item in expected["expected_matches"] if item["key"] != [key]]
        target_a = next(i + 1 for i, row in enumerate(source_a) if row["order_id"] == key)
        expected["expected_ambiguous_a"].append(target_a)

    elif category == "duplicate_in_both":
        key = base_ids[variant % len(base_ids)]
        duplicate_a = dict(base_records[variant % len(base_ids)])
        duplicate_b = dict(base_records[variant % len(base_ids)])
        duplicate_a["customer"] = "Duplicate A"
        duplicate_b["customer"] = "Duplicate B"
        dup_a_row = _add(source_a, duplicate_a)
        dup_b_row = _add(source_b, duplicate_b)
        original_a = next(item["row_a"] for item in expected["expected_matches"] if item["key"] == [key])
        original_b = next(item["row_b"] for item in expected["expected_matches"] if item["key"] == [key])
        expected["expected_duplicate_groups_a"].append({"key": [key], "row_numbers": [original_a, dup_a_row]})
        expected["expected_duplicate_groups_b"].append({"key": [key], "row_numbers": [original_b, dup_b_row]})
        expected["expected_matches"] = [item for item in expected["expected_matches"] if item["key"] != [key]]

    elif category == "missing_key":
        row_a = _add(source_a, {"order_id": "", "line_id": "1", "customer": "Blank key A", "amount": "9.00", "status": "OPEN"})
        row_b = _add(source_b, {"order_id": "   ", "line_id": "1", "customer": "Blank key B", "amount": "9.00", "status": "OPEN"})
        expected["expected_missing_keys_a"].append(row_a)
        expected["expected_missing_keys_b"].append(row_b)

    elif category == "composite_key":
        key_columns = ["order_id", "line_id"]
        source_a.clear()
        source_b.clear()
        expected["expected_matches"] = []
        for order_num in range(1, 6):
            order_id = f"COM-{variant:02d}-{order_num:02d}"
            for line_num in (1, 2):
                record = {
                    "order_id": order_id,
                    "line_id": str(line_num),
                    "customer": f"Buyer {order_num}",
                    "amount": f"{order_num * line_num * 10 + variant:.2f}",
                    "status": "PAID",
                }
                row_a = _add(source_a, record)
                row_b = _add(source_b, dict(record))
                expected["expected_matches"].append({
                    "row_a": row_a, "row_b": row_b,
                    "key": [order_id, str(line_num)], "status": "IDENTICAL", "differences": [],
                })
        # Same order_id appears twice per source; only the composite key is unique.

    elif category == "normalization":
        key = base_ids[variant % len(base_ids)]
        a_record = source_a[variant % len(base_ids)]
        b_record = source_b[variant % len(base_ids)]
        a_record["order_id"] = f" {key.upper()} "
        b_record["order_id"] = key.lower()
        a_record["status"] = "PAID"
        b_record["status"] = "paid"
        config["case_insensitive_keys"] = True
        config["case_insensitive_values"] = True
        for matched_item in expected["expected_matches"]:
            matched_item["key"] = [str(value).casefold() for value in matched_item["key"]]

    # Mix in a second discrepancy for some variants while keeping case-specific GT explicit.
    return source_a, source_b, expected, key_columns, config


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    randomizer = random.Random(SEED)
    formal_root = DATA_ROOT / "Formal"
    gt_root = DATA_ROOT / "Ground_Truth"
    metadata_root = DATA_ROOT / "Metadata"
    for folder in (formal_root, gt_root, metadata_root):
        folder.mkdir(parents=True, exist_ok=True)

    manifest_rows = []
    checksum_rows = []
    total_a = total_b = 0
    for category in CATEGORIES:
        for variant in range(1, 7):
            case_id = f"DR-{CATEGORIES.index(category) + 1:02d}-{variant:02d}"
            source_a, source_b, expected, keys, config = build_case(category, variant, randomizer)
            case_dir = formal_root / case_id
            path_a = case_dir / "source_a.csv"
            path_b = case_dir / "source_b.csv"
            _write_csv(path_a, source_a)
            _write_csv(path_b, source_b)

            gt_path = gt_root / f"{case_id}.json"
            gt_payload = {
                "case_id": case_id,
                "category": category,
                "key_columns": keys,
                "compare_columns": ["customer", "amount", "status"],
                "configuration": config,
                "source_a_rows": len(source_a),
                "source_b_rows": len(source_b),
                **expected,
                "ground_truth_method": "Scenario-construction labels assigned before running any reconciliation engine; no DataRecon or baseline prediction is used.",
            }
            gt_path.write_text(json.dumps(gt_payload, indent=2, ensure_ascii=False), encoding="utf-8")

            manifest_rows.append({
                "case_id": case_id,
                "category": category,
                "source_a": str(path_a.relative_to(ROOT)).replace("\\", "/"),
                "source_b": str(path_b.relative_to(ROOT)).replace("\\", "/"),
                "ground_truth": str(gt_path.relative_to(ROOT)).replace("\\", "/"),
                "key_columns": "|".join(keys),
                "compare_columns": "|".join(["customer", "amount", "status"]),
                "trim_whitespace": config["trim_whitespace"],
                "case_insensitive_keys": config["case_insensitive_keys"],
                "case_insensitive_values": config["case_insensitive_values"],
                "split": "formal",
            })
            total_a += len(source_a)
            total_b += len(source_b)
            checksum_rows.append((path_a, sha256_file(path_a)))
            checksum_rows.append((path_b, sha256_file(path_b)))
            checksum_rows.append((gt_path, sha256_file(gt_path)))

    manifest_path = metadata_root / "manifest.csv"
    with manifest_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(manifest_rows[0].keys()), lineterminator="\n")
        writer.writeheader()
        writer.writerows(manifest_rows)

    checksum_path = metadata_root / "SHA256SUMS.txt"
    checksum_path.write_text(
        "".join(f"{digest}  {path.relative_to(ROOT).as_posix()}\n" for path, digest in checksum_rows),
        encoding="utf-8",
    )

    summary = {
        "dataset_name": "DataRecon Lite Synthetic Reconciliation Benchmark",
        "dataset_version": "datarecon-benchmark-v1.0",
        "generated_on": "2026-11-16",
        "random_seed": SEED,
        "case_pairs": len(manifest_rows),
        "categories": {category: 6 for category in CATEGORIES},
        "source_a_records": total_a,
        "source_b_records": total_b,
        "ground_truth_cases": len(manifest_rows),
        "data_origin": "Synthetic records generated for coursework; no personal or real customer records.",
        "label_method": "Expected outputs are assigned directly from scenario construction, independently of DataRecon and baseline runs.",
        "limitations": [
            "Synthetic cases do not establish real-user validity or represent every operational data domain.",
            "The benchmark evaluates deterministic selected-key reconciliation, not fuzzy entity resolution.",
            "Case-level category counts are balanced by design; record-level class counts are not necessarily balanced.",
        ],
    }
    (metadata_root / "dataset_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
