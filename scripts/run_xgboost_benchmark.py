"""Preflight or run Amy Sim's original temporal XGBoost benchmark."""

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

from _workflow import ROOT, fresh_directory, parser_for, sha256, verify_hash, write_receipt

CONFIG = ROOT / "configs/xgboost_benchmark.json"


def validate_folds(frame, years):
    for year in years:
        splits = {
            "raw training": frame.loc[frame.year < year],
            "calibrated training": frame.loc[frame.year < year - 1],
            "calibration": frame.loc[frame.year == year - 1],
            "test": frame.loc[frame.year == year],
        }
        for name, part in splits.items():
            if part.empty or (name != "test" and part.Y.nunique() != 2):
                raise ValueError(f"Incomplete {name} data for test year {year}")


def verify_outputs(output, expected, config):
    import numpy as np
    import pandas as pd

    hashes = {}
    for suffix in ("oof_predictions", "calibrated_oof_predictions"):
        path = output / f"xgboost_{suffix}.csv"
        frame = pd.read_csv(path, dtype={"pipe_id": "string"})
        if list(frame.columns) != config["prediction_columns"]:
            raise ValueError(f"Unexpected prediction columns in {path.name}")
        if not np.isfinite(frame.predicted_probability).all() or not frame.predicted_probability.between(0, 1).all():
            raise ValueError(f"Invalid probability in {path.name}")
        actual = frame.set_index(["pipe_id", "year"]).y_true.sort_index()
        if actual.index.has_duplicates or not actual.equals(expected):
            raise ValueError(f"OOF keys or labels do not match the test folds in {path.name}")
        hashes[path.name] = sha256(path)
    path = output / "xgboost_fold_metrics.csv"
    metrics = pd.read_csv(path)
    if list(metrics.columns) != config["metric_columns"]:
        raise ValueError("Unexpected fold metric columns")
    pairs = set(zip(metrics.probability_type, metrics.test_year))
    if pairs != {(kind, year) for kind in ("raw", "calibrated") for year in config["test_years"]} or len(metrics) != len(pairs):
        raise ValueError("Expected one metric row per procedure and test year")
    for row in metrics.itertuples():
        calibrated = row.probability_type == "calibrated"
        if row.train_end != row.test_year - (2 if calibrated else 1):
            raise ValueError("Fold metric records the wrong training cutoff")
        if calibrated and row.calibration_year != row.test_year - 1:
            raise ValueError("Fold metric records the wrong calibration year")
    hashes[path.name] = sha256(path)
    return hashes


def main():
    parser = parser_for(__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--run", action="store_true", help="Fit all configured folds. Default: validate inputs only.")
    args = parser.parse_args()
    try:
        config = json.loads(CONFIG.read_bytes())
        source = ROOT / config["source"]
        source_hash = verify_hash(source, config["source_sha256"])
        data = args.input.resolve()
        input_hash = verify_hash(data, *config["input_sha256"].values())
        line_endings = next(label for label, digest in config["input_sha256"].items() if digest == input_hash)

        spec = importlib.util.spec_from_file_location("academic_xgboost", source)
        benchmark = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(benchmark)
        if benchmark.FEATURES != config["features"] or benchmark.PARAMETERS != config["parameters"]:
            raise ValueError("Benchmark source disagrees with the configuration")
        frame = benchmark.load_data(data)
        years = config["test_years"]
        validate_folds(frame, years)
        expected = frame.loc[frame.year.isin(years)].set_index(["pipe_id", "year"]).Y.sort_index()
        if len(expected) != config["output_rows"]:
            raise ValueError("Unexpected number of benchmark fold rows")
        output = args.output_dir.resolve()
        fresh_directory(output)
        receipt = {
            "contributor": config["contributor"], "input_sha256": input_hash,
            "input_line_endings": line_endings, "source_sha256": source_hash,
            "config_sha256": sha256(CONFIG), "test_years": years,
            "expected_oof_rows_per_procedure": len(expected), "trained": args.run,
        }
        if args.run:
            subprocess.run(
                [sys.executable, "-B", str(source), "--input", str(data), "--output-dir",
                 str(output), "--test-years", *map(str, years)], cwd=ROOT, check=True,
            )
            receipt["output_sha256"] = verify_outputs(output, expected, config)
        write_receipt(output / "benchmark_receipt.json", receipt)
    except (ValueError, OSError, ImportError, KeyError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"XGBoost benchmark failed: {exc}\n")


if __name__ == "__main__":
    main()
