"""Validate the hash-pinned canonical G17 schedule without changing the source CSV."""

import json
import shutil
import sys
import tempfile
from pathlib import Path

from _workflow import ROOT, fresh_directory, parser_for, verify_hash, verify_raw, write_receipt

AUDIT = ROOT / "results/g17_baseline.json"


def main():
    parser = parser_for(__doc__)
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--schedule", type=Path, required=True)
    args = parser.parse_args()
    try:
        baseline = json.loads(AUDIT.read_bytes())
        inputs = verify_raw(args.data_dir)
        inputs["schedule"] = verify_hash(args.schedule, baseline["sha256"])

        import numpy as np
        import pandas as pd

        sys.path.insert(0, str(ROOT / "src"))
        from build_baseline import IRON
        from build_cost_submissions import read_units, validate

        if len(read_units(args.schedule)) != baseline["rows"]:
            raise ValueError("Schedule circle count differs from the canonical G17 reference")
        pipes = pd.read_csv(args.data_dir / "pipes.csv", dtype={"Pipe ID": str})
        history = pd.read_csv(args.data_dir / "train.csv", dtype={"Pipe ID": str})
        starts = pipes[["GPS x1", "GPS y1"]].to_numpy()
        ends = pipes[["GPS x2", "GPS y2"]].to_numpy()
        output = args.output_dir.resolve()
        fresh_directory(output)
        # The existing validator writes its sidecar next to the submitted CSV.
        with tempfile.TemporaryDirectory(prefix="g17-") as directory:
            copy = Path(directory) / "G17_single_merge.csv"
            shutil.copyfile(args.schedule, copy)
            verify_hash(copy, inputs["schedule"])
            report = validate(
                copy, pipes, history, starts, ends, (starts + ends) / 2,
                np.linalg.norm(ends - starts, axis=1), pipes.Material.isin(IRON).to_numpy(),
            )
        write_receipt(output / "g17_validation.json", {"input_sha256": inputs, **report})
    except (ValueError, OSError, ImportError, AssertionError) as exc:
        parser.exit(1, f"G17 validation failed: {exc or 'invalid CSV, coverage, or completion'}\n")


if __name__ == "__main__":
    main()
