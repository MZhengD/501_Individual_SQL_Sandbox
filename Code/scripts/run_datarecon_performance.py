"""Generate and measure DataRecon performance datasets."""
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

from datarecon.engine import reconcile_dataframes
from benchmarks.predictions import run_pandas_outer_merge_baseline

SIZES = [1_000, 10_000, 50_000]
REPEATS = 10
WARMUP_RUNS = 1
PERF_DATA = ROOT / "Dataset" / "DataRecon_Benchmark" / "Performance"
PERF_OUT = ROOT / "Experiments" / "DataRecon" / "Performance_Results"


def generate_frames(size: int):
    rows_a = []
    rows_b = []
    for index in range(size):
        record_a = {
            "order_id": f"PERF-{index:07d}",
            "customer": f"Customer-{index % 5000:04d}",
            "amount": f"{100 + (index % 1000) * 0.75:.2f}",
            "status": "PAID" if index % 3 else "PENDING",
        }
        record_b = dict(record_a)
        if index % 100 == 0:
            record_b["amount"] = f"{float(record_b['amount']) + 1.0:.2f}"
        rows_a.append(record_a)
        if index % 125 != 0:
            rows_b.append(record_b)
    for extra in range(max(1, size // 1000)):
        rows_b.append({
            "order_id": f"PERF-B-{extra:06d}",
            "customer": "B-only",
            "amount": "19.99",
            "status": "OPEN",
        })
    return pd.DataFrame(rows_a), pd.DataFrame(rows_b)


def measure(function):
    # One warm-up run is executed and excluded from the reported samples.
    output = None
    for _ in range(WARMUP_RUNS):
        output = function()
    values = []
    for _ in range(REPEATS):
        start = time.perf_counter()
        output = function()
        values.append((time.perf_counter() - start) * 1000.0)
    return output, values


def main():
    PERF_DATA.mkdir(parents=True, exist_ok=True)
    PERF_OUT.mkdir(parents=True, exist_ok=True)
    raw = []
    summaries = []

    for size in SIZES:
        source_a, source_b = generate_frames(size)
        prefix = f"performance_{size}"
        path_a = PERF_DATA / f"{prefix}_source_a.csv"
        path_b = PERF_DATA / f"{prefix}_source_b.csv"
        source_a.to_csv(path_a, index=False)
        source_b.to_csv(path_b, index=False)

        datarecon_output, datarecon_times = measure(
            lambda: reconcile_dataframes(
                source_a, source_b, ["order_id"],
                compare_columns=["customer", "amount", "status"],
            )
        )
        performance_metadata = {
            "key_columns": ["order_id"],
            "compare_columns": ["customer", "amount", "status"],
            "configuration": {
                "trim_whitespace": True,
                "case_insensitive_keys": False,
                "case_insensitive_values": False,
            },
        }
        pandas_output, pandas_times = measure(
            lambda: run_pandas_outer_merge_baseline(source_a, source_b, performance_metadata)
        )
        for method, values in (("DataRecon", datarecon_times), ("PandasOuterMerge", pandas_times)):
            for repeat_index, elapsed in enumerate(values, start=1):
                raw.append({
                    "dataset_rows_a": size,
                    "dataset_rows_b": len(source_b),
                    "method": method,
                    "repeat": repeat_index,
                    "runtime_ms": f"{elapsed:.6f}",
                })
            sorted_values = sorted(values)
            summaries.append({
                "dataset_rows_a": size,
                "dataset_rows_b": len(source_b),
                "method": method,
                "runs": len(values),
                "median_runtime_ms": statistics.median(values),
                "min_runtime_ms": min(values),
                "max_runtime_ms": max(values),
                "p95_runtime_ms_nearest_rank": sorted_values[max(0, int(__import__("math").ceil(0.95 * len(sorted_values))) - 1)],
                "output_item_count": datarecon_output.matched_count if method == "DataRecon" else len(pandas_output["matches"]),
            })
        print(f"size={size}: DataRecon median={statistics.median(datarecon_times):.3f} ms; Pandas median={statistics.median(pandas_times):.3f} ms")

    raw_path = PERF_OUT / "performance_raw_runs.csv"
    with raw_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(raw[0].keys()), lineterminator="\n")
        writer.writeheader()
        writer.writerows(raw)
    summary_path = PERF_OUT / "performance_summary.csv"
    with summary_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summaries[0].keys()), lineterminator="\n")
        writer.writeheader()
        writer.writerows(summaries)
    environment = {
        "platform": platform.platform(),
        "python": platform.python_version(),
        "pandas": pd.__version__,
        "repeats": REPEATS,
        "warmup_runs_excluded": WARMUP_RUNS,
        "sizes": SIZES,
        "measurement_scope": "In-memory full-output processing time; CSV disk read/write excluded. Both methods materialize record-level match outputs.",
        "p95_note": "Nearest-rank P95 is descriptive only with 10 repetitions; not a stable population estimate.",
        "memory_usage": "Not measured; no memory profiler was configured in this runtime.",
    }
    (PERF_OUT / "performance_environment.json").write_text(json.dumps(environment, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
