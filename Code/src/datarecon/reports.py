"""Structured run reports for DataRecon Lite."""
from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from typing import Any, Dict, Iterable, Optional
from uuid import uuid4

APP_VERSION = "0.2.0"
REPORT_VERSION = "1.0"


def file_metadata(filename: str, content: bytes) -> Dict[str, Any]:
    """Return safe upload metadata without storing the raw file content."""
    return {
        "filename": Path(filename).name,
        "size_bytes": len(content),
        "sha256": sha256(content).hexdigest(),
    }


def _normalise_issue(issue: Any, *, source: str, severity: str) -> Dict[str, Any]:
    if isinstance(issue, dict):
        payload = dict(issue)
    else:
        payload = {
            "error_code": getattr(issue, "code", "E_UNKNOWN" if severity == "ERROR" else "W_UNKNOWN"),
            "message": getattr(issue, "message", str(issue)),
            "row_number": getattr(issue, "row", None),
            "column_name": getattr(issue, "column", None),
            "details": getattr(issue, "details", {}) or {},
        }
    return {
        "error_code": str(payload.get("error_code", payload.get("code", "E_UNKNOWN" if severity == "ERROR" else "W_UNKNOWN"))),
        "severity": severity,
        "message": str(payload.get("message", "Unspecified issue")),
        "source": source,
        "row_number": payload.get("row_number", payload.get("row")),
        "column_name": payload.get("column_name", payload.get("column")),
        "details": payload.get("details", {}) or {},
    }


def build_run_report(
    *,
    source_a: Dict[str, Any],
    source_b: Dict[str, Any],
    configuration: Dict[str, Any],
    result: Optional[Any] = None,
    errors: Optional[Iterable[Any]] = None,
    warnings: Optional[Iterable[Any]] = None,
    source_a_errors: Optional[Iterable[Any]] = None,
    source_b_errors: Optional[Iterable[Any]] = None,
    source_a_warnings: Optional[Iterable[Any]] = None,
    source_b_warnings: Optional[Iterable[Any]] = None,
    failure_stage: Optional[str] = None,
) -> Dict[str, Any]:
    """Build an auditable report for a successful, warning, or failed run.

    The report contains file metadata and hashes, not uploaded raw CSV bytes.
    A failed validation run never carries partial reconciliation results.
    """
    error_items = []
    warning_items = []
    error_items.extend(_normalise_issue(item, source="GENERAL", severity="ERROR") for item in (errors or []))
    error_items.extend(_normalise_issue(item, source="SOURCE_A", severity="ERROR") for item in (source_a_errors or []))
    error_items.extend(_normalise_issue(item, source="SOURCE_B", severity="ERROR") for item in (source_b_errors or []))
    warning_items.extend(_normalise_issue(item, source="GENERAL", severity="WARNING") for item in (warnings or []))
    warning_items.extend(_normalise_issue(item, source="SOURCE_A", severity="WARNING") for item in (source_a_warnings or []))
    warning_items.extend(_normalise_issue(item, source="SOURCE_B", severity="WARNING") for item in (source_b_warnings or []))

    if error_items:
        status = "FAILED"
        result_payload = None
        summary = None
    else:
        result_payload = result.to_dict() if hasattr(result, "to_dict") else (dict(result) if result is not None else None)
        summary = None
        if result_payload is not None:
            summary_keys = (
                "source_a_rows", "source_b_rows", "matched_count", "identical_count",
                "discrepant_count", "only_in_a_count", "only_in_b_count",
                "duplicate_key_rows_a", "duplicate_key_rows_b", "null_key_rows_a",
                "null_key_rows_b", "ambiguous_counterpart_rows_a", "ambiguous_counterpart_rows_b",
            )
            summary = {key: result_payload.get(key) for key in summary_keys}
        status = "COMPLETED_WITH_WARNINGS" if warning_items else "COMPLETED"

    return {
        "report_version": REPORT_VERSION,
        "run_id": f"DR-{uuid4().hex[:12].upper()}",
        "created_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "application_version": APP_VERSION,
        "status": status,
        "failure_stage": failure_stage,
        "input_files": {"source_a": source_a, "source_b": source_b},
        "configuration": configuration,
        "summary": summary,
        "errors": error_items,
        "warnings": warning_items,
        "result": result_payload,
    }
