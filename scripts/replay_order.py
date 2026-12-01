"""Verify frozen inputs and replay the original 02_OVERLAP_CREDIT order."""

import json
import shutil
import tempfile
import subprocess
import sys
from pathlib import Path

from _workflow import (
    REPLAY, ROOT, fresh_directory, parser_for, require_columns, verify_hash,
    verify_raw, write_receipt,
)


def main():
    parser = parser_for(__doc__)
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--bundle-dir", type=Path, required=True)
    args = parser.parse_args()
    try:
        evidence = json.loads(REPLAY.read_bytes())
        inputs = verify_raw(args.data_dir)
        bundle = args.bundle_dir.resolve()
        expected_bundle = {**evidence["bundle_input_sha256"], **evidence["script_and_recipe_sha256"]}
        for name, digest in expected_bundle.items():
            inputs[name] = verify_hash(bundle / name, digest)
        require_columns(bundle / "inputs/CMS001_predictions_2027.csv", ("pipe_id", "predicted_repair_cost"))

        import numpy as np

        with np.load(bundle / "inputs/F168_curves_2027.npz", allow_pickle=False) as curves:
            if curves["pipe_id"].ndim != 1 or curves["survival"].shape != (len(curves["pipe_id"]), 25):
                raise ValueError("Invalid F168 forecast schema; expected one 25-year curve per pipe")

        output = args.output_dir.resolve()
        fresh_directory(output)
        with tempfile.TemporaryDirectory(prefix="order-bundle-") as directory:
            staged = Path(directory)
            (staged / "inputs").mkdir()
            for name, digest in expected_bundle.items():
                shutil.copyfile(bundle / name, staged / name)
                verify_hash(staged / name, digest)
            subprocess.run(
                [sys.executable, "-B", str(staged / "reproduce.py"), "--data-dir",
                 str(args.data_dir.resolve()), "--output-dir", str(output)],
                cwd=ROOT, check=True,
            )
        outputs = {name: verify_hash(output / name, digest) for name, digest in evidence["output_sha256"].items()}
        write_receipt(output / "replay_receipt.json", {
            "workflow": "02_OVERLAP_CREDIT",
            "input_sha256": inputs,
            "output_sha256": outputs,
            "construction_cost_no_future_leaks": evidence["construction_cost_no_future_leaks"],
            "completion_year_no_future_leaks": evidence["completion_year_no_future_leaks"],
            "work_units": evidence["work_units"],
        })
    except (ValueError, OSError, ImportError, KeyError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Replay failed: {exc}\n")


if __name__ == "__main__":
    main()
