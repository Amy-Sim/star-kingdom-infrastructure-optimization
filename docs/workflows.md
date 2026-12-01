# Verified portfolio workflows

Use explicit paths to authorized local inputs and a new output directory. Use the absolute path to a script when calling it outside this directory. Run with `-B` to avoid writing bytecode caches into source or evidence folders.

| Workflow | Command from this directory | Environment |
| --- | --- | --- |
| Frozen construction order | `python -B scripts/replay_order.py --data-dir <raw-dir> --bundle-dir <joint-order-dir> --output-dir <fresh-dir>` | [Replay requirements](../requirements/replay.txt) |
| Canonical G17 validation | `python -B scripts/validate_schedule.py --data-dir <raw-dir> --schedule <G17.csv> --output-dir <fresh-dir>` | [Core requirements](../requirements/core.txt) |
| Amy Sim's XGBoost benchmark | `python -B scripts/run_xgboost_benchmark.py --input <master.csv> --output-dir <fresh-dir>` | [XGBoost requirements](../requirements/xgboost.txt). Append `--run` to fit the original folds. |

The frozen-order wrapper checks the original source and inputs, then stages a temporary bundle so the unchanged script can find files beside it. It checks all five output digests. G17 validation works on a temporary schedule copy. The XGBoost wrapper verifies the included [original Amy Sim implementation](../src/models/xgboost_predictions.py) against its pinned SHA-256. It defaults to preflight and verifies both input byte representations and temporal fold availability. The benchmark's historical manifest writes the local input path. Use the separate portable receipt for sharing after release review.

## PowerShell example with authorized local assets

From the portfolio directory, set `$assets` to the folder containing your authorized assets. The layout below is an example, and can be changed to match your local paths. Use the documented package versions in separate environments.

```powershell
$assets = [IO.Path]::GetFullPath((Join-Path $PWD '../authorized-star-kingdom-inputs'))
$rawDir = Join-Path $assets 'data'
$replayBundle = Join-Path $assets 'joint-order'
$g17Csv = Join-Path $assets 'schedules/G17_single_merge.csv'
$masterCsv = Join-Path $assets 'benchmark/leak_prediction_master.csv'
$outputRoot = Join-Path ([IO.Path]::GetTempPath()) ('star-kingdom-' + [guid]::NewGuid().ToString('N'))
$replayOut = Join-Path $outputRoot 'frozen-order'
$g17Out = Join-Path $outputRoot 'g17-validation'
$benchmarkOut = Join-Path $outputRoot 'xgboost-preflight'

python -m venv .venv/core
python -m venv .venv/replay
python -m venv .venv/xgboost
$core = Join-Path $PWD '.venv/core/Scripts/python.exe'
$replay = Join-Path $PWD '.venv/replay/Scripts/python.exe'
$xgb = Join-Path $PWD '.venv/xgboost/Scripts/python.exe'
& $core -m pip install -r requirements/core.txt
& $replay -m pip install -r requirements/replay.txt
& $xgb -m pip install -r requirements/xgboost.txt

& $core -B scripts/validate_schedule.py --data-dir $rawDir --schedule $g17Csv --output-dir $g17Out
& $replay -B scripts/replay_order.py --data-dir $rawDir --bundle-dir $replayBundle --output-dir $replayOut
& $xgb -B scripts/run_xgboost_benchmark.py --input $masterCsv --output-dir $benchmarkOut
```

The benchmark command above validates inputs without fitting. To reproduce the original folds, supply the verified historical CRLF master and append `--run`, using a new output directory. For the integration tests below, expose the same paths as environment variables:

```powershell
$env:SK_DATA_DIR = $rawDir
$env:SK_REPLAY_BUNDLE = $replayBundle
$env:SK_G17_CSV = $g17Csv
$env:SK_XGBOOST_MASTER = $masterCsv
```

## Evidence and interpretation

- [Frozen replay evidence](../results/frozen_order_replay.json) records 38,455 circles, the five verified hashes, 2046 completion, and $192,907,258.31 without future leaks. Its recorded $73.71M public score is historical evidence.
- [G17 baseline](../results/g17_baseline.json) records 59,117 circles, zero uncovered iron, 2045 completion, and $185,394,202.26 without future leaks. G17 is the documented final academic selection. Its $79,168,928.88 public result was recorded by the academic team. Neither local workflow calls the official evaluator.
- [XGBoost verification](../results/xgboost_benchmark_verification.json) reports exact OOF probabilities and fold metrics across 138,833 pipe-years per procedure. CSV hashes differ solely by line endings. The benchmark is Amy Sim's standalone work. The team comparison also used Ryota Sato's CatBoost and Mar Nacianceno's LightGBM. F168 is a separate team forecasting stack. Prior use of 2026 limits holdout claims.

The [input contract](../data/INPUTS.md) identifies assets withheld from this candidate. The [release checklist](release_checklist.md) records the publication gates.

## Tests

Run independent tests with the core dependencies:

```powershell
python -B -m unittest discover -s tests -v
```

For asset-dependent tests, set the appropriate variables from the input contract, then run each test in its corresponding environment:

```powershell
& $replay -B -m unittest discover -s tests/integration -k frozen_order -v
& $core -B -m unittest discover -s tests/integration -k g17 -v
& $xgb -B -m unittest discover -s tests/integration -k xgboost -v
```

The XGBoost integration fits the existing frozen benchmark. The tests report a missing asset explicitly. The historical regional geometry check remains in the academic archive and requires an unavailable original geometry module.

See the [construction rules](construction_rules.md) for the corrected formula and local rounding convention.
