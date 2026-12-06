#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PYTHON="${PYTHON:-python}"
export PYTHONPATH="$PWD/src:$PWD${PYTHONPATH:+:$PYTHONPATH}"
"$PYTHON" --version
"$PYTHON" -m compileall -q src scripts benchmarks app.py
"$PYTHON" -m pytest -q \
  tests/test_datarecon_engine.py \
  tests/test_datarecon_reports.py \
  tests/test_datarecon_benchmark.py \
  tests/test_datarecon_app_contract.py \
  tests/test_datarecon_individual_study.py \
  --cov=datarecon --cov-report=term-missing --cov-fail-under=80
"$PYTHON" -m pytest -q tests/test_validator.py tests/test_errors.py
"$PYTHON" -m pytest -q tests/test_smoke.py tests/test_app.py tests/test_i18n.py
"$PYTHON" scripts/check_datarecon_dataset.py
"$PYTHON" scripts/check_individual_study.py
