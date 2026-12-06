"""JSON, reconciliation CSV and structured error/warning exports."""
from __future__ import annotations

import csv
import io
import json
from typing import Any, Dict

from .engine import ReconciliationResult


def to_json(payload: ReconciliationResult | Dict[str, Any]) -> str:
    """Serialize either a reconciliation result or a complete run report."""
    data = payload.to_dict() if hasattr(payload, "to_dict") else payload
    return json.dumps(data, ensure_ascii=False, indent=2, default=str)


def to_csv(result: ReconciliationResult) -> str:
    output = io.StringIO(newline="")
    fields = [
        "status", "key", "row_a", "row_b", "column", "value_a", "value_b",
        "record_a", "record_b", "details",
    ]
    writer = csv.DictWriter(output, fieldnames=fields)
    writer.writeheader()

    def safe_json(value):
        return json.dumps(value, ensure_ascii=False, default=str)

    for item in result.matched:
        if item["differences"]:
            for difference in item["differences"]:
                writer.writerow({
                    "status": item["status"], "key": "|".join(item["key"]),
                    "row_a": item["row_a"], "row_b": item["row_b"],
                    "column": difference["column"], "value_a": difference["value_a"],
                    "value_b": difference["value_b"],
                    "record_a": safe_json(item["record_a"]),
                    "record_b": safe_json(item["record_b"]),
                })
        else:
            writer.writerow({
                "status": "IDENTICAL", "key": "|".join(item["key"]),
                "row_a": item["row_a"], "row_b": item["row_b"],
                "record_a": safe_json(item["record_a"]),
                "record_b": safe_json(item["record_b"]),
            })

    for status, records, side in (
        ("ONLY_IN_A", result.only_in_a, "A"),
        ("ONLY_IN_B", result.only_in_b, "B"),
    ):
        for item in records:
            writer.writerow({
                "status": status, "key": "|".join(item["key"]),
                "row_a": item["row_number"] if side == "A" else "",
                "row_b": item["row_number"] if side == "B" else "",
                "record_a": safe_json(item["record"]) if side == "A" else "",
                "record_b": safe_json(item["record"]) if side == "B" else "",
            })

    for side, groups in (("A", result.duplicate_keys_a), ("B", result.duplicate_keys_b)):
        for item in groups:
            writer.writerow({
                "status": f"DUPLICATE_KEY_{side}", "key": "|".join(item["key"]),
                "details": safe_json({"row_numbers": item["row_numbers"], "records": item["records"]}),
            })

    for side, records in (("A", result.null_key_records_a), ("B", result.null_key_records_b)):
        for item in records:
            writer.writerow({
                "status": f"MISSING_KEY_{side}",
                "row_a": item["row_number"] if side == "A" else "",
                "row_b": item["row_number"] if side == "B" else "",
                "record_a": safe_json(item["record"]) if side == "A" else "",
                "record_b": safe_json(item["record"]) if side == "B" else "",
            })

    for side, records in (("A", result.ambiguous_key_records_a), ("B", result.ambiguous_key_records_b)):
        for item in records:
            writer.writerow({
                "status": f"AMBIGUOUS_DUPLICATE_COUNTERPART_{side}",
                "key": "|".join(item["key"]),
                "row_a": item["row_number"] if side == "A" else "",
                "row_b": item["row_number"] if side == "B" else "",
                "record_a": safe_json(item["record"]) if side == "A" else "",
                "record_b": safe_json(item["record"]) if side == "B" else "",
                "details": item["reason"],
            })
    return output.getvalue()


def to_issues_csv(report: Dict[str, Any]) -> str:
    """Export structured errors and warnings without including raw records."""
    output = io.StringIO(newline="")
    fields = ["run_id", "severity", "error_code", "source", "message", "row_number", "column_name", "details"]
    writer = csv.DictWriter(output, fieldnames=fields)
    writer.writeheader()
    for severity, key in (("ERROR", "errors"), ("WARNING", "warnings")):
        for item in report.get(key, []):
            writer.writerow({
                "run_id": report.get("run_id", ""),
                "severity": severity,
                "error_code": item.get("error_code", ""),
                "source": item.get("source", ""),
                "message": item.get("message", ""),
                "row_number": item.get("row_number") or "",
                "column_name": item.get("column_name") or "",
                "details": json.dumps(item.get("details", {}), ensure_ascii=False, default=str),
            })
    return output.getvalue()
