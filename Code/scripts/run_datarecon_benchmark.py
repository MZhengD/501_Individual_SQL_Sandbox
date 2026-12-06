"""Run the DataRecon engine and a direct pandas outer-merge baseline."""
from __future__ import annotations

import csv
import json
import platform
import statistics
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "Code" / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from benchmarks.evaluation import aggregate_case_metrics, evaluate_case
from benchmarks.predictions import run_datarecon, run_pandas_outer_merge_baseline
from datarecon.engine import reconcile_dataframes
from schemaguard.config import Config
from schemaguard.csv_validator import validate_csv

DATA_ROOT = ROOT / "Dataset" / "DataRecon_Benchmark"
OUT_ROOT = ROOT / "Experiments" / "DataRecon"
REPEATS = 5


def _load_case(manifest_row: dict):
    path_a = ROOT / manifest_row["source_a"]
    path_b = ROOT / manifest_row["source_b"]
    validation_a = validate_csv(path_a, Config())
    validation_b = validate_csv(path_b, Config())
    if not validation_a.ok or not validation_b.ok:
        raise RuntimeError(f"Validation failed for {manifest_row['case_id']}: {validation_a.errors} {validation_b.errors}")
    a = validation_a.dataframe
    b = validation_b.dataframe
    # Pandas baseline uses conventional CSV NA parsing; DataRecon uses the
    # string-preserving validator path. Empty key strings remain blank in DataRecon.
    pandas_a = pd.read_csv(path_a, dtype=str, keep_default_na=False)
    pandas_b = pd.read_csv(path_b, dtype=str, keep_default_na=False)
    metadata = {
        "case_id": manifest_row["case_id"],
        "key_columns": manifest_row["key_columns"].split("|"),
        "compare_columns": manifest_row["compare_columns"].split("|"),
        "configuration": {
            "trim_whitespace": str(manifest_row["trim_whitespace"]).lower() == "true",
            "case_insensitive_keys": str(manifest_row["case_insensitive_keys"]).lower() == "true",
            "case_insensitive_values": str(manifest_row["case_insensitive_values"]).lower() == "true",
        },
    }
    gt_path = ROOT / manifest_row["ground_truth"]
    ground_truth = json.loads(gt_path.read_text(encoding="utf-8"))
    return a, b, pandas_a, pandas_b, metadata, ground_truth


def _measure(function, repeats: int):
    samples = []
    output = None
    for _ in range(repeats):
        start = time.perf_counter()
        output = function()
        samples.append((time.perf_counter() - start) * 1000.0)
    return output, samples


def main():
    manifest_path = DATA_ROOT / "Metadata" / "manifest.csv"
    with manifest_path.open(encoding="utf-8", newline="") as handle:
        manifest = list(csv.DictReader(handle))

    raw_rows = []
    case_rows = []
    metrics_by_method = {}
    for method in ("DataRecon", "PandasOuterMerge"):
        metrics_by_method[method] = []

    for row in manifest:
        a, b, pandas_a, pandas_b, metadata, ground_truth = _load_case(row)

        datarecon_prediction, datarecon_times = _measure(
            lambda: run_datarecon(a, b, metadata), REPEATS
        )
        pandas_prediction, pandas_times = _measure(
            lambda: run_pandas_outer_merge_baseline(pandas_a, pandas_b, metadata), REPEATS
        )

        for method, prediction, timings in (
            ("DataRecon", datarecon_prediction, datarecon_times),
            ("PandasOuterMerge", pandas_prediction, pandas_times),
        ):
            evaluated = evaluate_case(ground_truth, prediction)
            metrics_by_method[method].append(evaluated)
            for repeat_index, elapsed in enumerate(timings, start=1):
                raw_rows.append({
                    "case_id": row["case_id"],
                    "category": row["category"],
                    "method": method,
                    "repeat": repeat_index,
                    "runtime_ms": f"{elapsed:.6f}",
                    "predicted_match_pairs": evaluated["predicted_match_pairs"],
                    "expected_match_pairs": evaluated["expected_match_pairs"],
                    "pair_precision": f"{evaluated['pair_matching']['precision']:.6f}",
                    "pair_recall": f"{evaluated['pair_matching']['recall']:.6f}",
                    "pair_f1": f"{evaluated['pair_matching']['f1']:.6f}",
                    "false_automatic_match_rate": f"{evaluated['false_automatic_match_rate']:.6f}",
                    "exact_case_correct": evaluated["exact_case_correct"],
                })
            case_rows.append({
                "case_id": row["case_id"],
                "category": row["category"],
                "method": method,
                "pair_precision": evaluated["pair_matching"]["precision"],
                "pair_recall": evaluated["pair_matching"]["recall"],
                "pair_f1": evaluated["pair_matching"]["f1"],
                "discrepancy_precision": evaluated["discrepant_pair_detection"]["precision"],
                "discrepancy_recall": evaluated["discrepant_pair_detection"]["recall"],
                "discrepancy_f1": evaluated["discrepant_pair_detection"]["f1"],
                "only_a_f1": evaluated["only_in_a_detection"]["f1"],
                "only_b_f1": evaluated["only_in_b_detection"]["f1"],
                "duplicate_a_f1": evaluated["duplicate_group_a_detection"]["f1"],
                "duplicate_b_f1": evaluated["duplicate_group_b_detection"]["f1"],
                "missing_a_f1": evaluated["missing_key_a_detection"]["f1"],
                "missing_b_f1": evaluated["missing_key_b_detection"]["f1"],
                "ambiguous_a_f1": evaluated["ambiguous_counterpart_a_detection"]["f1"],
                "ambiguous_b_f1": evaluated["ambiguous_counterpart_b_detection"]["f1"],
                "matched_status_accuracy": evaluated["matched_status_accuracy"],
                "false_automatic_match_rate": evaluated["false_automatic_match_rate"],
                "exact_case_correct": evaluated["exact_case_correct"],
                "median_runtime_ms": statistics.median(datarecon_times if method == "DataRecon" else pandas_times),
            })

    raw_path = OUT_ROOT / "Raw_Results" / "benchmark_raw_runs.csv"
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    with raw_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(raw_rows[0].keys()), lineterminator="\n")
        writer.writeheader()
        writer.writerows(raw_rows)

    case_path = OUT_ROOT / "Evaluation_Results" / "benchmark_case_results.csv"
    case_path.parent.mkdir(parents=True, exist_ok=True)
    with case_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(case_rows[0].keys()), lineterminator="\n")
        writer.writeheader()
        writer.writerows(case_rows)

    overall = {
        method: aggregate_case_metrics(results, method)
        for method, results in metrics_by_method.items()
    }
    category_results = {}
    for method, results in metrics_by_method.items():
        category_results[method] = {}
        for category in sorted({item["category"] for item in results}):
            category_results[method][category] = aggregate_case_metrics(
                [item for item in results if item["category"] == category], method
            )

    runtime_summary = {}
    for method in ("DataRecon", "PandasOuterMerge"):
        values = [float(row["runtime_ms"]) for row in raw_rows if row["method"] == method]
        runtime_summary[method] = {
            "runs": len(values),
            "median_runtime_ms": statistics.median(values),
            "p95_runtime_ms": sorted(values)[max(0, int(round(0.95 * len(values))) - 1)],
        }

    report = {
        "benchmark_version": "datarecon-benchmark-v1.0",
        "case_pairs": len(manifest),
        "repeats_per_case_method": REPEATS,
        "methods": ["DataRecon", "PandasOuterMerge"],
        "environment": {
            "platform": platform.platform(),
            "python": platform.python_version(),
            "pandas": pd.__version__,
        },
        "overall_metrics": overall,
        "category_metrics": category_results,
        "runtime_summary": runtime_summary,
        "interpretation_note": (
            "PandasOuterMerge is a direct outer-merge baseline without DataRecon's duplicate-key, "
            "blank-key and normalization safeguards. The comparison measures the consequences of "
            "these explicit safeguards under the frozen synthetic benchmark; it is not a claim that "
            "DataRecon is universally superior to all reconciliation systems."
        ),
    }
    report_path = OUT_ROOT / "Evaluation_Results" / "benchmark_summary.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(json.dumps({"overall_metrics": overall, "runtime_summary": runtime_summary}, indent=2))


if __name__ == "__main__":
    main()
