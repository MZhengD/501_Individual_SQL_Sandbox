# 501 Individual SQL Sandbox

This sandbox contains the individual investigation for:

**A Restricted SQL-Dump Adapter for DataRecon Lite: Output Equivalence and Ingestion Costs**

## Scope

- Restricted single-table SQL dump: CREATE TABLE, INSERT INTO ... VALUES, optional column lists, multiple value groups, NULL, quoted strings, doubled quotes.
- No database connection and no arbitrary SQL execution.
- The group DataRecon engine is reused unchanged.

## Main results

- Main formal cases: 60/60 complete-result equivalence.
- Held-out individual-study cases: 20/20 equivalence.
- Parse success: 80/80.
- Unsupported-input rejection: 4/4.
- Median in-memory ingestion + reconciliation (main): SQL 1.44 ms; CSV 2.37 ms.

## Reproduce

From this directory, set PYTHONPATH to Code/src, then run:

    python -m pytest Code/tests/test_sql_adapter.py -q
    python Code/scripts/run_individual_sql_study.py

Use the existing project venv at 501_DataRecon_v2_work/Code/.venv.

## Artifacts

- Experiments/study_summary.json
- Experiments/main_results.csv
- Experiments/heldout_results.csv
- Experiments/rejection_results.csv
- Experiments/SQL_Dumps/
- Experiments/pipeline.png
- Experiments/pytest_sql_adapter.txt
- Report_Work/ZhengDa_3230802_DataReconSQLAdapter.docx

The group project 501_DataRecon_v2_work was not modified.
