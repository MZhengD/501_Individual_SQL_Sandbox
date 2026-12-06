"""Environment smoke checks for active DataRecon dependencies."""
from __future__ import annotations

import importlib.util
import sys

import pandas
import pytest
import datarecon


def test_supported_python_version():
    assert sys.version_info >= (3, 10)


def test_datarecon_package_importable():
    assert callable(datarecon.reconcile_dataframes)


def test_pandas_dependency_importable():
    assert pandas.__version__


def test_streamlit_dependency_importable_when_installed():
    if importlib.util.find_spec("streamlit") is None:
        pytest.skip("Streamlit is required for the UI runtime but is not installed in this test environment.")
    import streamlit
    assert streamlit.__version__
