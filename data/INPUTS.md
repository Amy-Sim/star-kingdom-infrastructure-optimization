# Authorized local inputs

This candidate omits course datasets, per-pipe predictions, schedule CSVs, notebooks with historical outputs, fitted models, and the original frozen-order replay bundle. Keep them outside the candidate and pass their local paths to the commands.

| Input | Contract | Integration environment variable |
| --- | --- | --- |
| Pipe inventory and leak history | A directory containing hash-pinned `pipes.csv` and `train.csv`. Required fields include pipe ID, material, surface, and both endpoint coordinates for inventory, and pipe ID, date, and repair cost for history. See the [replay input hashes](../results/frozen_order_replay.json). | `SK_DATA_DIR` |
| Joint-order bundle | Original `reproduce.py`, `recipe.json`, `inputs/CMS001_predictions_2027.csv`, and `inputs/F168_curves_2027.npz`. The NPZ has pipe IDs and one 25-year survival curve per ID. The files must match the [frozen receipt](../results/frozen_order_replay.json). | `SK_REPLAY_BUNDLE` |
| Canonical G17 | The hash-pinned headerless two-field `"(x, y)",radius` CSV. The [baseline receipt](../results/g17_baseline.json) identifies the source by digest. | `SK_G17_CSV` |
| XGBoost master | Cleaned pipe-year CSV containing `pipe_id`, `year`, `Y`, `material`, `surface`, `pipe_length`, and `pipe_age`. Pipe-year keys are unique and no pipe remains after its first recorded leak. Verified LF Git and CRLF historical hashes are recorded in the [benchmark config](../configs/xgboost_benchmark.json). The full reproduction check uses CRLF. | `SK_XGBOOST_MASTER` |

Amy Sim’s [original XGBoost implementation](../src/models/xgboost_predictions.py) is included byte-for-byte. The wrapper verifies it against the [source hash](../configs/xgboost_benchmark.json).

For a local reproduction, use the authorized original preservation packages. Do not download private assets or check copies into this candidate. F168 retraining, regional reconstruction, and CMS001 fitted inference are outside these three workflows.
