from __future__ import annotations

import json

from datarecon.engine import reconcile_dataframes
from datarecon.exports import to_issues_csv, to_json
from datarecon.reports import build_run_report, file_metadata
import pandas as pd


def test_file_metadata_records_hash_without_raw_content():
    payload = b"id,value\n1,A\n"
    metadata = file_metadata("source.csv", payload)
    assert metadata["filename"] == "source.csv"
    assert metadata["size_bytes"] == len(payload)
    assert len(metadata["sha256"]) == 64
    assert "raw" not in metadata


def test_successful_run_report_contains_summary_and_result():
    a = pd.DataFrame([{"id": "1", "value": "A"}])
    b = pd.DataFrame([{"id": "1", "value": "A"}])
    result = reconcile_dataframes(a, b, ["id"])
    report = build_run_report(
        source_a=file_metadata("a.csv", b"id,value\n1,A\n"),
        source_b=file_metadata("b.csv", b"id,value\n1,A\n"),
        configuration={"key_columns": ["id"]},
        result=result,
    )
    assert report["status"] == "COMPLETED"
    assert report["summary"]["matched_count"] == 1
    assert report["result"]["matched_count"] == 1
    assert report["run_id"].startswith("DR-")
    assert json.loads(to_json(report))["status"] == "COMPLETED"


def test_failed_run_report_has_no_partial_result_and_exports_issue():
    report = build_run_report(
        source_a=file_metadata("a.csv", b"bad"),
        source_b=file_metadata("b.csv", b"bad"),
        configuration={},
        source_a_errors=[{"code": "E_FILE_EMPTY", "message": "Source A is empty."}],
        failure_stage="CSV_VALIDATION",
    )
    assert report["status"] == "FAILED"
    assert report["result"] is None
    assert report["summary"] is None
    assert "E_FILE_EMPTY" in to_issues_csv(report)


def test_warnings_change_status_but_do_not_discard_success_result():
    a = pd.DataFrame([{"id": "1", "value": "A"}])
    b = pd.DataFrame([{"id": "1", "value": "A"}])
    result = reconcile_dataframes(a, b, ["id"])
    report = build_run_report(
        source_a=file_metadata("a.csv", b"id,value\n1,A\n"),
        source_b=file_metadata("b.csv", b"id,value\n1,A\n"),
        configuration={},
        result=result,
        source_a_warnings=[{"code": "W_NO_DATA_ROWS", "message": "Example warning"}],
    )
    assert report["status"] == "COMPLETED_WITH_WARNINGS"
    assert report["result"] is not None
    assert len(report["warnings"]) == 1
