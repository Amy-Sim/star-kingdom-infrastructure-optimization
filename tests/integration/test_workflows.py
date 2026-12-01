"""Asset-dependent checks. Explicit environment variables must point to authorized files."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def asset(name):
    path = os.environ.get(name)
    if not path or not Path(path).exists():
        raise ValueError(f"Set {name} to the authorized local input before running this test")
    return Path(path).resolve()


class ReleaseWorkflows(unittest.TestCase):
    def run_workflow(self, script, arguments, check):
        with tempfile.TemporaryDirectory(prefix="star-kingdom-release-") as directory:
            output = Path(directory) / "output"
            result = subprocess.run(
                [sys.executable, "-B", str(ROOT / "scripts" / script), *map(str, arguments),
                 "--output-dir", str(output)],
                cwd=directory, capture_output=True, text=True, timeout=120,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            check(output)

    def test_frozen_order(self):
        def check(output):
            expected = json.loads((ROOT / "results/frozen_order_replay.json").read_bytes())
            verification = json.loads((output / "verification.json").read_bytes())
            for path, digest in expected["output_sha256"].items():
                self.assertEqual(hashlib.sha256((output / path).read_bytes()).hexdigest(), digest, path)
            for key in ("work_units", "all_iron_covered", "completed_by_2051",
                        "construction_cost_no_future_leaks", "completion_year_no_future_leaks"):
                self.assertEqual(verification[key], expected[key])

        self.run_workflow("replay_order.py", [
            "--data-dir", asset("SK_DATA_DIR"), "--bundle-dir", asset("SK_REPLAY_BUNDLE"),
        ], check)

    def test_g17(self):
        def check(output):
            report = json.loads((output / "g17_validation.json").read_bytes())
            self.assertEqual(report["work_unit_count"], 59_117)
            self.assertEqual(report["uncovered_iron_count"], 0)
            self.assertEqual(report["skipped_units"], 37_314)
            self.assertEqual(report["completion_year"], 2045)
            self.assertTrue(report["completed_by_2051"])
            self.assertEqual(report["construction_cost"], 185_394_202.26)

        self.run_workflow("validate_schedule.py", [
            "--data-dir", asset("SK_DATA_DIR"), "--schedule", asset("SK_G17_CSV"),
        ], check)

    def test_xgboost(self):
        def check(output):
            original = json.loads((ROOT / "results/xgboost_benchmark_verification.json").read_bytes())
            for name, file in original["files"].items():
                if name.endswith(".csv"):
                    content = (output / name).read_bytes().replace(b"\r\n", b"\n")
                    self.assertEqual(hashlib.sha256(content).hexdigest(), file["historical_sha256"], name)
            receipt = json.loads((output / "benchmark_receipt.json").read_bytes())
            self.assertTrue(receipt["trained"])
            self.assertEqual(receipt["input_line_endings"], "CRLF")
            manifest = json.loads((output / "xgboost_run_manifest.json").read_bytes())
            config = json.loads((ROOT / "configs/xgboost_benchmark.json").read_bytes())
            for key in ("features", "parameters", "test_years", "versions", "calibration", "output_rows"):
                self.assertEqual(manifest[key], config[key], key)
            self.assertEqual(manifest["input_sha256"], config["input_sha256"]["CRLF"])
            self.assertEqual(manifest["script_sha256"], config["source_sha256"])

        self.run_workflow("run_xgboost_benchmark.py", [
            "--input", asset("SK_XGBOOST_MASTER"), "--run",
        ], check)
