import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ReleaseInterfaces(unittest.TestCase):
    def test_missing_external_inputs_do_not_create_outputs(self):
        for name, inputs in (
            ("replay_order.py", ("--data-dir", "--bundle-dir")),
            ("validate_schedule.py", ("--data-dir", "--schedule")),
            ("run_xgboost_benchmark.py", ("--input",)),
        ):
            with self.subTest(script=name), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                args = [item for option in inputs for item in (option, str(root / "missing"))]
                output = root / "output"
                result = subprocess.run(
                    [sys.executable, "-B", str(ROOT / "scripts" / name), *args,
                     "--output-dir", str(output)], cwd=root, capture_output=True, text=True, timeout=30,
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Required input is missing", result.stderr)
                self.assertFalse(output.exists())
