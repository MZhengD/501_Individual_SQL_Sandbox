from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP_SOURCE = (ROOT / "app.py").read_text(encoding="utf-8")
I18N_SOURCE = (ROOT / "src" / "datarecon" / "i18n.py").read_text(encoding="utf-8")


def test_app_exposes_datarecon_workflow_and_not_legacy_schema_labels():
    required = [
        "Source A CSV", "Source B CSV", "Key column(s)", "Fields to compare",
        "Run reconciliation", "Matched records", "Only in one source",
        "Duplicate keys", "Missing keys", "Ambiguous counterparts",
        "Download full run report (JSON)", "Download reconciliation results (CSV)",
    ]
    for text in required:
        assert text in (APP_SOURCE + I18N_SOURCE)
    assert "SchemaGuard Lite" not in APP_SOURCE
    assert "SAFE / WARNING / BREAKING" not in APP_SOURCE


def test_app_uses_structured_validation_and_no_partial_result_on_failure():
    assert "validate_csv(io.BytesIO(uploaded.getvalue()), Config())" in APP_SOURCE
    assert '"failure_stage"' in (ROOT / "src" / "datarecon" / "reports.py").read_text(encoding="utf-8") or "failure_stage" in APP_SOURCE
    assert "No partial reconciliation result was produced" in APP_SOURCE
    assert "sha256" in APP_SOURCE or "file_metadata" in APP_SOURCE


def test_app_requires_explicit_key_selection():
    assert 'default=[]' in APP_SOURCE
    assert 'E_KEY_SELECTION_REQUIRED' in APP_SOURCE
    assert 'if "compare_columns" in st.session_state' in APP_SOURCE
    assert 'if column in compare_options' in APP_SOURCE