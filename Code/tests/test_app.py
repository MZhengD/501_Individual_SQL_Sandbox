"""Smoke tests for the active DataRecon Streamlit page and exports."""
from __future__ import annotations
import json
from pathlib import Path
import pytest
streamlit = pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest
import pandas as pd
from datarecon.engine import reconcile_dataframes
from datarecon.exports import to_csv, to_json

ROOT = Path(__file__).resolve().parents[2]
APP_PATH = ROOT / "Code" / "app.py"


def test_app_initial_render_is_english_and_stable():
    source = APP_PATH.read_text(encoding="utf-8")
    assert not any("\u4e00" <= char <= "\u9fff" for char in source)
    app = AppTest.from_file(str(APP_PATH), default_timeout=15)
    app.run()
    assert not app.exception
    assert app.title[0].value == "DataRecon Lite"


def test_json_and_csv_exports_include_reconciliation_context():
    a = pd.DataFrame([{"id":"1","value":"old"},{"id":"2","value":"left"}])
    b = pd.DataFrame([{"id":"1","value":"new"},{"id":"3","value":"right"}])
    result = reconcile_dataframes(a, b, ["id"])
    payload = json.loads(to_json(result))
    assert payload["discrepant_count"] == 1
    assert payload["only_in_a_count"] == 1
    assert payload["only_in_b_count"] == 1
    csv_text = to_csv(result)
    assert "DISCREPANT" in csv_text
    assert "old" in csv_text and "new" in csv_text
    assert "left" in csv_text and "right" in csv_text


def test_app_has_no_dynamic_code_execution_or_unsafe_html():
    source = APP_PATH.read_text(encoding="utf-8")
    assert "eval(" not in source
    assert "exec(" not in source
    assert "unsafe_allow_html=True" not in source

def test_app_can_switch_to_simplified_and_traditional_chinese():
    app = AppTest.from_file(str(APP_PATH), default_timeout=15)
    app.run()
    assert not app.exception
    assert app.subheader[0].value == "What this tool does"

    app.selectbox[0].select("zh-Hans").run()
    assert not app.exception
    assert app.subheader[0].value == "这个工具做什么"

    app.selectbox[0].select("zh-Hant").run()
    assert not app.exception
    assert app.subheader[0].value == "這個工具做什麼"
