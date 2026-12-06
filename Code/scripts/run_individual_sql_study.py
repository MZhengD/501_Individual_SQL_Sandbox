from __future__ import annotations

import csv
import io
import json
import statistics
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Code" / "src"))

from datarecon.engine import reconcile_dataframes
from datarecon.sql_adapter import SqlParseError, dataframe_to_sql_dump, parse_sql_dump

OUT = ROOT / "Experiments"
DUMPS = OUT / "SQL_Dumps"
DUMPS.mkdir(parents=True, exist_ok=True)
MAIN_DUMPS = DUMPS / "main"
HELD_DUMPS = DUMPS / "heldout"
MAIN_DUMPS.mkdir(exist_ok=True)
HELD_DUMPS.mkdir(exist_ok=True)


def load_csv_text(text: str) -> pd.DataFrame:
    return pd.read_csv(io.StringIO(text), dtype=str, keep_default_na=True)


def reconcile(a: pd.DataFrame, b: pd.DataFrame, keys: list[str], compare: list[str]):
    return reconcile_dataframes(
        a,
        b,
        keys,
        compare_columns=compare,
        source_a_name="Source A",
        source_b_name="Source B",
        trim_whitespace=True,
        case_insensitive_keys=False,
        case_insensitive_values=False,
    )


def fingerprint(result) -> str:
    return json.dumps(result.to_dict(), sort_keys=True, ensure_ascii=False, default=str)


def do_case(case_id: str, a_path: Path, b_path: Path, keys: list[str], compare: list[str], dump_dir: Path, *, without_column_list: bool = False):
    a_text = a_path.read_text(encoding="utf-8")
    b_text = b_path.read_text(encoding="utf-8")
    t0 = time.perf_counter()
    a = load_csv_text(a_text)
    b = load_csv_text(b_text)
    csv_result = reconcile(a, b, keys, compare)
    csv_ms = (time.perf_counter() - t0) * 1000.0
    a_sql = dataframe_to_sql_dump(a, include_column_list=not without_column_list)
    b_sql = dataframe_to_sql_dump(b, include_column_list=not without_column_list)
    dump_dir.mkdir(parents=True, exist_ok=True)
    (dump_dir / "source_a.sql").write_text(a_sql, encoding="utf-8")
    (dump_dir / "source_b.sql").write_text(b_sql, encoding="utf-8")
    t1 = time.perf_counter()
    a2 = parse_sql_dump(a_sql)
    b2 = parse_sql_dump(b_sql)
    sql_result = reconcile(a2, b2, keys, compare)
    sql_ms = (time.perf_counter() - t1) * 1000.0
    return {
        "case_id": case_id,
        "csv_ms": csv_ms,
        "sql_ms": sql_ms,
        "parse_reconcile_overhead_ms": sql_ms - csv_ms,
        "equivalent": fingerprint(csv_result) == fingerprint(sql_result),
        "csv_fingerprint": fingerprint(csv_result),
        "sql_fingerprint": fingerprint(sql_result),
    }


def main():
    manifest = pd.read_csv(ROOT / "Dataset/DataRecon_Benchmark/Metadata/manifest.csv")
    rows = []
    for _, row in manifest.iterrows():
        keys = str(row["key_columns"]).split("|")
        compare = str(row["compare_columns"]).split("|")
        result = do_case(
            str(row["case_id"]),
            ROOT / str(row["source_a"]).replace("\\", "/"),
            ROOT / str(row["source_b"]).replace("\\", "/"),
            keys,
            compare,
            MAIN_DUMPS / str(row["case_id"]),
        )
        result["category"] = row["category"]
        rows.append(result)
    main_df = pd.DataFrame(rows)
    main_df.to_csv(OUT / "main_results.csv", index=False, encoding="utf-8")

    held_manifest = pd.read_csv(ROOT / "Dataset/DataRecon_Individual_Study/Metadata/manifest.csv")
    held_rows = []
    for i, (_, row) in enumerate(held_manifest.iterrows()):
        result = do_case(
            str(row["case_id"]),
            ROOT / str(row["source_a"]).replace("\\", "/"),
            ROOT / str(row["source_b"]).replace("\\", "/"),
            ["record_key"],
            ["customer", "amount", "status"],
            HELD_DUMPS / str(row["case_id"]),
            without_column_list=(i % 2 == 1),
        )
        result["category"] = row["category"]
        result["syntax_variant"] = "no_column_list" if i % 2 == 1 else "column_list"
        held_rows.append(result)
    held_df = pd.DataFrame(held_rows)
    held_df.to_csv(OUT / "heldout_results.csv", index=False, encoding="utf-8")

    # Unsupported-syntax checks: these must fail explicitly, not silently produce rows.
    rejection_samples = {
        "select_only": "SELECT * FROM orders;",
        "multi_table": "INSERT INTO a (id) VALUES ('1');\nINSERT INTO b (id) VALUES ('2');",
        "missing_values": "INSERT INTO orders (id) VALUES;",
        "bad_value_count": "INSERT INTO orders (id, name) VALUES ('1');",
    }
    rejections = []
    for name, sql in rejection_samples.items():
        try:
            parse_sql_dump(sql)
            outcome = "ACCEPTED_UNEXPECTEDLY"
            error = ""
        except Exception as exc:
            outcome = "REJECTED"
            error = f"{type(exc).__name__}: {exc}"
        rejections.append({"case": name, "outcome": outcome, "error": error})
    pd.DataFrame(rejections).to_csv(OUT / "rejection_results.csv", index=False, encoding="utf-8")

    # Small runtime comparison using the 60 main cases.
    summary = {
        "main_cases": int(len(main_df)),
        "main_equivalent": int(main_df["equivalent"].sum()),
        "main_parse_success": int(len(main_df)),
        "main_median_sql_ms": float(statistics.median(main_df["sql_ms"])),
        "main_median_csv_ms": float(statistics.median(main_df["csv_ms"])),
        "main_median_overhead_ms": float(statistics.median(main_df["parse_reconcile_overhead_ms"])),
        "heldout_cases": int(len(held_df)),
        "heldout_equivalent": int(held_df["equivalent"].sum()),
        "heldout_parse_success": int(len(held_df)),
        "heldout_median_sql_ms": float(statistics.median(held_df["sql_ms"])),
        "heldout_median_csv_ms": float(statistics.median(held_df["csv_ms"])),
        "rejection_checks": int(len(rejections)),
        "rejections_passed": int(sum(1 for r in rejections if r["outcome"] == "REJECTED")),
        "syntax_variants": held_df["syntax_variant"].value_counts().to_dict(),
    }
    (OUT / "study_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
