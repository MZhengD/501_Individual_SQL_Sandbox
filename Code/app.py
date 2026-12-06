"""DataRecon Lite Streamlit application."""
from __future__ import annotations

import hashlib
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import pandas as pd
import streamlit as st

from datarecon.engine import reconcile_dataframes
from datarecon.exports import to_csv, to_issues_csv, to_json
from datarecon.reports import APP_VERSION, build_run_report, file_metadata
from datarecon.i18n import (
    COMPARE_FIELDS_LABEL,
    DEFAULT_LANGUAGE,
    KEY_CASE_LABEL,
    KEY_COLUMNS_LABEL,
    LANGUAGE_LABEL,
    LANGUAGE_LABELS,
    LANGUAGE_OPTIONS,
    TRIM_WHITESPACE_LABEL,
    VALUE_CASE_LABEL,
    translate,
)
from schemaguard.config import Config
from schemaguard.csv_validator import validate_csv

st.set_page_config(page_title="DataRecon Lite", page_icon="🔎", layout="wide")


def _validated(uploaded):
    return validate_csv(io.BytesIO(uploaded.getvalue()), Config())


def _records_frame(items, language: str):
    if not items:
        return pd.DataFrame()
    rows = []
    for item in items:
        row = {translate("Key", language): " | ".join(item.get("key", []))}
        if "row_a" in item:
            row[translate("Source A record #", language)] = item["row_a"]
            row[translate("Source B record #", language)] = item["row_b"]
        if "row_number" in item:
            row[translate("Source record #", language)] = item["row_number"]
        if "status" in item:
            row[translate("Status", language)] = item["status"]
        if item.get("differences"):
            row[translate("Differences", language)] = "; ".join(
                f"{difference['column']}: A={difference['value_a']!r}, B={difference['value_b']!r}"
                for difference in item["differences"]
            )
        if item.get("reason"):
            row[translate("Reason", language)] = item["reason"]
        if item.get("row_numbers"):
            row[translate("Record numbers", language)] = ", ".join(str(number) for number in item["row_numbers"])
        rows.append(row)
    return pd.DataFrame(rows)


def _matched_frame(items, language: str):
    rows = []
    for item in items:
        differences = item.get("differences", [])
        difference_values = "; ".join(
            f"{difference['column']}: A={difference['value_a']!r}, B={difference['value_b']!r}"
            for difference in differences
        ) or translate("None", language)
        rows.append(
            {
                translate("Key", language): " | ".join(item.get("key", [])),
                translate("Status", language): translate(item.get("status", ""), language),
                translate("Changed fields", language): ", ".join(
                    difference["column"] for difference in differences
                )
                or translate("None", language),
                translate("Difference values", language): difference_values,
            }
        )
    return pd.DataFrame(rows)


def _full_records_frame(items, language: str | None = None):
    """Return one full source-data row per record, without record-number columns."""
    rows = []
    for item in items:
        records = item.get("records")
        if records:
            rows.extend(dict(record) for record in records)
        elif "record" in item:
            rows.append(dict(item["record"]))
    return pd.DataFrame(rows)


def _issue(code: str, message: str, *, source: str = "GENERAL") -> dict:
    return {
        "error_code": code,
        "message": message,
        "source": source,
        "details": {},
    }


def _signature(source_a_meta, source_b_meta, configuration) -> str:
    payload = {
        "source_a_sha256": source_a_meta["sha256"],
        "source_b_sha256": source_b_meta["sha256"],
        "configuration": configuration,
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()


def _show_failed_report(report: dict, language: str) -> None:
    st.error(translate("Reconciliation could not be completed. No partial reconciliation result was produced.", language))
    for item in report.get("errors", []):
        source = item.get("source", "GENERAL")
        row_text = f" · {translate('row', language)} {item['row_number']}" if item.get("row_number") else ""
        col_text = f" · {translate('column', language)} {item['column_name']}" if item.get("column_name") else ""
        st.write(f"**{source} — {item['error_code']}**{row_text}{col_text}: {item['message']}")
    st.download_button(
        translate("Download structured error report (JSON)", language),
        to_json(report),
        file_name=f"datarecon_error_report_{report['run_id']}.json",
        mime="application/json",
    )
    st.download_button(
        translate("Download errors and warnings (CSV)", language),
        to_issues_csv(report),
        file_name=f"datarecon_issues_{report['run_id']}.csv",
        mime="text/csv",
    )


def main():
    current_language = st.session_state.get("language", DEFAULT_LANGUAGE)
    language = st.sidebar.selectbox(
        LANGUAGE_LABEL,
        options=LANGUAGE_OPTIONS,
        format_func=lambda code: LANGUAGE_LABELS[code],
        index=LANGUAGE_OPTIONS.index(current_language) if current_language in LANGUAGE_OPTIONS else 0,
        key="language",
    )

    previous_language = st.session_state.get("_last_language")
    if previous_language is None:
        st.session_state["_last_language"] = language

    def tr(text: str) -> str:
        return translate(text, language)

    st.title("DataRecon Lite")
    st.caption(tr("Reconcile two CSV sources, identify record-level discrepancies, and export an auditable report."))
    st.info(
        tr("Matching is deterministic and key-based. Duplicate and missing keys are flagged, never guessed. Original source files are not modified.")
    )

    with st.sidebar:
        st.header(tr("1 · Upload sources"))
        file_a = st.file_uploader("Source A CSV", type=["csv"], key="source_a")
        file_b = st.file_uploader("Source B CSV", type=["csv"], key="source_b")

    if not file_a or not file_b:
        st.subheader(tr("What this tool does"))
        st.markdown(tr("1. Validate both CSV files.\n2. Match records using one or more shared key columns.\n3. Compare selected shared fields and classify identical or discrepant records.\n4. Report records found only in one source.\n5. Surface duplicate keys, missing keys, and ambiguous counterparts for manual investigation.\n6. Export a run report and reconciliation results."))
        st.caption(tr("Example use: comparing order exports from two systems or reconciling inventory snapshots."))
        st.caption(tr("Application version: {version}").format(version=APP_VERSION))
        return

    bytes_a = file_a.getvalue()
    bytes_b = file_b.getvalue()
    meta_a = file_metadata(file_a.name, bytes_a)
    meta_b = file_metadata(file_b.name, bytes_b)

    validation_a = _validated(file_a)
    validation_b = _validated(file_b)

    source_a_errors = validation_a.errors if not validation_a.ok else []
    source_b_errors = validation_b.errors if not validation_b.ok else []
    source_a_warnings = validation_a.warnings if validation_a.ok else []
    source_b_warnings = validation_b.warnings if validation_b.ok else []

    if source_a_errors or source_b_errors:
        failed_report = build_run_report(
            source_a=meta_a,
            source_b=meta_b,
            configuration={},
            source_a_errors=source_a_errors,
            source_b_errors=source_b_errors,
            source_a_warnings=source_a_warnings,
            source_b_warnings=source_b_warnings,
            failure_stage="CSV_VALIDATION",
        )
        _show_failed_report(failed_report, language)
        return

    df_a = validation_a.dataframe
    df_b = validation_b.dataframe
    common_columns = [column for column in df_a.columns if column in df_b.columns]
    if not common_columns:
        failed_report = build_run_report(
            source_a=meta_a,
            source_b=meta_b,
            configuration={},
            errors=[_issue("E_NO_COMMON_COLUMNS", tr("The two files have no identically named columns."))],
            failure_stage="COLUMN_INTERSECTION",
        )
        _show_failed_report(failed_report, language)
        return

    with st.sidebar:
        st.header(tr("2 · Configure reconciliation"))
        if previous_language != language:
            for state_name, saved_name in (
                ("key_columns", "_saved_key_columns"),
                ("compare_columns", "_saved_compare_columns"),
                ("trim_whitespace", "_saved_trim_whitespace"),
                ("case_insensitive_keys", "_saved_case_insensitive_keys"),
                ("case_insensitive_values", "_saved_case_insensitive_values"),
            ):
                if saved_name in st.session_state:
                    st.session_state[state_name] = st.session_state[saved_name]
        key_columns = st.multiselect(
            tr("Key column(s)"),
            options=common_columns,
            default=[] if "key_columns" not in st.session_state else st.session_state["key_columns"],
            help=tr("Choose one or more shared columns that uniquely identify records."),
            key="key_columns",
        )
        compare_options = [column for column in common_columns if column not in key_columns]
        if "compare_columns" in st.session_state:
            st.session_state["compare_columns"] = [
                column for column in st.session_state["compare_columns"]
                if column in compare_options
            ]
        compare_columns = st.multiselect(
            tr("Fields to compare"),
            options=compare_options,
            default=compare_options if "compare_columns" not in st.session_state else st.session_state["compare_columns"],
            key="compare_columns",
        )
        trim_whitespace = st.checkbox(tr("Trim leading/trailing whitespace"), value=st.session_state.get("trim_whitespace", True), key="trim_whitespace")
        case_insensitive_keys = st.checkbox(tr("Ignore key letter case"), value=st.session_state.get("case_insensitive_keys", False), key="case_insensitive_keys")
        case_insensitive_values = st.checkbox(tr("Ignore compared-value letter case"), value=st.session_state.get("case_insensitive_values", False), key="case_insensitive_values")
        run_clicked = st.button(tr("Run reconciliation"), type="primary", use_container_width=True)
        st.session_state["_saved_key_columns"] = list(key_columns)
        st.session_state["_saved_compare_columns"] = list(compare_columns)
        st.session_state["_saved_trim_whitespace"] = trim_whitespace
        st.session_state["_saved_case_insensitive_keys"] = case_insensitive_keys
        st.session_state["_saved_case_insensitive_values"] = case_insensitive_values
        st.session_state["_last_language"] = language

    st.subheader(tr("Input overview"))
    column_a, column_b = st.columns(2)
    column_a.metric(tr("Source A records"), len(df_a))
    column_a.caption(tr("{name} · {columns} columns · {bytes:,} bytes").format(name=file_a.name, columns=len(df_a.columns), bytes=meta_a["size_bytes"]))
    column_b.metric(tr("Source B records"), len(df_b))
    column_b.caption(tr("{name} · {columns} columns · {bytes:,} bytes").format(name=file_b.name, columns=len(df_b.columns), bytes=meta_b["size_bytes"]))

    with st.expander(tr("Preview source files")):
        preview_a, preview_b = st.columns(2)
        preview_a.dataframe(df_a.head(10), use_container_width=True, hide_index=True)
        preview_b.dataframe(df_b.head(10), use_container_width=True, hide_index=True)

    if source_a_warnings or source_b_warnings:
        with st.expander(tr("Input validation warnings"), expanded=False):
            for issue in source_a_warnings:
                st.warning(tr("Source A · {code}: {message}").format(code=issue.code, message=issue.message))
            for issue in source_b_warnings:
                st.warning(tr("Source B · {code}: {message}").format(code=issue.code, message=issue.message))

    configuration = {
        "key_columns": list(key_columns),
        "compare_columns": list(compare_columns),
        "trim_whitespace": trim_whitespace,
        "case_insensitive_keys": case_insensitive_keys,
        "case_insensitive_values": case_insensitive_values,
    }
    current_signature = _signature(meta_a, meta_b, configuration)

    if run_clicked:
        errors = []
        if not key_columns:
            errors.append(_issue("E_KEY_SELECTION_REQUIRED", tr("Select at least one key column.")))
        if not compare_columns:
            errors.append(_issue("E_COMPARE_SELECTION_REQUIRED", tr("Select at least one field to compare.")))
        if errors:
            failed_report = build_run_report(
                source_a=meta_a, source_b=meta_b, configuration=configuration,
                errors=errors, source_a_warnings=source_a_warnings,
                source_b_warnings=source_b_warnings, failure_stage="CONFIGURATION",
            )
            st.session_state["datarecon_last_run"] = {"signature": current_signature, "report": failed_report, "result": None}
        else:
            try:
                result = reconcile_dataframes(
                    df_a,
                    df_b,
                    key_columns,
                    compare_columns=compare_columns,
                    source_a_name=file_a.name,
                    source_b_name=file_b.name,
                    trim_whitespace=trim_whitespace,
                    case_insensitive_keys=case_insensitive_keys,
                    case_insensitive_values=case_insensitive_values,
                )
                run_report = build_run_report(
                    source_a=meta_a,
                    source_b=meta_b,
                    configuration=configuration,
                    result=result,
                    source_a_warnings=source_a_warnings,
                    source_b_warnings=source_b_warnings,
                )
                st.session_state["datarecon_last_run"] = {
                    "signature": current_signature,
                    "report": run_report,
                    "result": result,
                }
            except (ValueError, TypeError) as exc:
                failed_report = build_run_report(
                    source_a=meta_a,
                    source_b=meta_b,
                    configuration=configuration,
                    errors=[_issue("E_RECONCILIATION_INPUT", str(exc))],
                    source_a_warnings=source_a_warnings,
                    source_b_warnings=source_b_warnings,
                    failure_stage="RECONCILIATION",
                )
                st.session_state["datarecon_last_run"] = {
                    "signature": current_signature,
                    "report": failed_report,
                    "result": None,
                }
            except Exception:
                # Do not expose stack traces or raw record contents to the UI.
                failed_report = build_run_report(
                    source_a=meta_a,
                    source_b=meta_b,
                    configuration=configuration,
                    errors=[_issue("E_INTERNAL", tr("An unexpected processing error occurred. No partial result was retained."))],
                    source_a_warnings=source_a_warnings,
                    source_b_warnings=source_b_warnings,
                    failure_stage="RECONCILIATION",
                )
                st.session_state["datarecon_last_run"] = {
                    "signature": current_signature,
                    "report": failed_report,
                    "result": None,
                }

    stored = st.session_state.get("datarecon_last_run")
    if not stored or stored.get("signature") != current_signature:
        st.warning(tr("Select the key columns and fields to compare, then run reconciliation."))
        return

    report = stored["report"]
    result = stored["result"]
    if result is None:
        _show_failed_report(report, language)
        return

    st.subheader(tr("Reconciliation summary"))
    metrics = st.columns(5)
    metrics[0].metric(tr("Matched"), result.matched_count)
    metrics[1].metric(tr("Identical"), result.identical_count)
    metrics[2].metric(tr("Discrepant"), result.discrepant_count)
    metrics[3].metric(tr("Only in A"), result.only_in_a_count)
    metrics[4].metric(tr("Only in B"), result.only_in_b_count)
    st.caption(
        tr("Keys: {keys} · Compared fields: {fields} · Run ID: {run_id}").format(
            keys=", ".join(result.key_columns),
            fields=", ".join(result.compared_columns),
            run_id=report["run_id"],
        )
    )
    if report["warnings"]:
        with st.expander(tr("Warnings ({count})").format(count=len(report["warnings"]))):
            for warning in report["warnings"]:
                st.warning(tr("{source} · {code}: {message}").format(
                    source=warning["source"], code=warning["error_code"], message=warning["message"]
                ))

    tabs = st.tabs([
        tr("Matched records"), tr("Only in one source"), tr("Duplicate keys"), tr("Missing keys"),
        tr("Ambiguous counterparts"), tr("Export"),
    ])
    with tabs[0]:
        st.dataframe(_matched_frame(result.matched, language), use_container_width=True, hide_index=True)
        if not result.matched:
            st.info(tr("No matched records."))
        else:
            only_discrepant = st.checkbox(
                tr("Only show discrepant matched records"), key="show_only_discrepant"
            )
            visible = [
                item for item in result.matched
                if not only_discrepant or item.get("status") == "DISCREPANT"
            ]
            if not visible:
                st.info(tr("No discrepant matched records."))
            else:
                labels = [" | ".join(item["key"]) for item in visible]
                selected_label = st.selectbox(tr("Inspect matched record"), options=labels)
                selected = next(
                    item for item in visible if " | ".join(item["key"]) == selected_label
                )
                st.markdown(f"**{tr('A/B values')}** · {selected_label}")
                different_columns = {
                    difference["column"] for difference in selected.get("differences", [])
                }
                detail_rows = []
                for column in result.compared_columns:
                    detail_rows.append(
                        {
                            tr("Field"): column,
                            tr("Source A"): selected["record_a"].get(column, ""),
                            tr("Source B"): selected["record_b"].get(column, ""),
                            tr("Result"): tr("Different") if column in different_columns else tr("Same"),
                        }
                    )
                st.dataframe(pd.DataFrame(detail_rows), use_container_width=True, hide_index=True)
    with tabs[1]:
        left, right = st.columns(2)
        left.markdown(f"**{tr('Only in Source A')}**")
        left.dataframe(_full_records_frame(result.only_in_a, language), use_container_width=True, hide_index=True)
        right.markdown(f"**{tr('Only in Source B')}**")
        right.dataframe(_full_records_frame(result.only_in_b, language), use_container_width=True, hide_index=True)
    with tabs[2]:
        left, right = st.columns(2)
        left.markdown(f"**{tr('Duplicate keys in A')}**")
        left.dataframe(_full_records_frame(result.duplicate_keys_a, language), use_container_width=True, hide_index=True)
        right.markdown(f"**{tr('Duplicate keys in B')}**")
        right.dataframe(_full_records_frame(result.duplicate_keys_b, language), use_container_width=True, hide_index=True)
    with tabs[3]:
        left, right = st.columns(2)
        left.markdown(f"**{tr('Missing key values in A')}**")
        left.dataframe(_full_records_frame(result.null_key_records_a, language), use_container_width=True, hide_index=True)
        right.markdown(f"**{tr('Missing key values in B')}**")
        right.dataframe(_full_records_frame(result.null_key_records_b, language), use_container_width=True, hide_index=True)
    with tabs[4]:
        left, right = st.columns(2)
        left.markdown(f"**{tr('Unique rows blocked by duplicate keys in B')}**")
        left.dataframe(_full_records_frame(result.ambiguous_key_records_a, language), use_container_width=True, hide_index=True)
        right.markdown(f"**{tr('Unique rows blocked by duplicate keys in A')}**")
        right.dataframe(_full_records_frame(result.ambiguous_key_records_b, language), use_container_width=True, hide_index=True)
    with tabs[5]:
        st.download_button(
            tr("Download full run report (JSON)"), to_json(report),
            file_name=f"datarecon_report_{report['run_id']}.json", mime="application/json",
        )
        st.download_button(
            tr("Download reconciliation results (CSV)"), to_csv(result),
            file_name=f"datarecon_results_{report['run_id']}.csv", mime="text/csv",
        )
        st.download_button(
            tr("Download errors and warnings (CSV)"), to_issues_csv(report),
            file_name=f"datarecon_issues_{report['run_id']}.csv", mime="text/csv",
        )
        with st.expander(tr("Run report preview")):
            st.json(report)
        st.caption(tr("The JSON report includes record values. Store exported reports securely when source files contain confidential data."))


if __name__ == "__main__":
    main()
