# Star Kingdom: Infrastructure Risk Prediction & Optimization

A machine learning and spatial optimization project for predicting pipeline failures and planning long-term infrastructure replacement under uncertainty and budget constraints.

**43,039 pipes · 25 years (2027–2051) · $250M total construction budget**  
The academic team scheduled circular work areas under a $10M annual allocation with carryover.

**Technology stack** · Python, pandas, NumPy, scikit-learn, XGBoost, SciPy, and Numba.

## My Contributions

**Machine learning and statistical evaluation.** As Amy Sim, I developed the standalone XGBoost first-leak benchmark, including expanding-window out-of-fold evaluation, a prior-year probability calibration procedure, and comparisons of discrimination, probability error, and expected leak counts.

**Post-project engineering and reproducibility.** I preserved the academic evidence, built portable commands for the three workflows, and added input fingerprints, isolated run outputs, and regression tests. I also fixed two simulator defects involving half-cent rounding and exact budget affordability.

## Results at a Glance

| Result | Verified evidence |
| --- | --- |
| Pooled first-leak probability error | The calibrated procedure reduced pooled **Brier score by 14.28%** and **log loss by 9.03%** relative to raw XGBoost. |
| Ranking trade-off | Pooled average precision decreased from **0.318501** to **0.300773**. The calibrated procedure uses a shorter training window, so the comparison cannot isolate calibration alone. |
| XGBoost reproduction | **138,833 held-out pipe-year predictions per procedure** matched exactly in key order, labels, and numerical probabilities. All eight fold metric rows matched. CSV bytes differed only in newline encoding. |
| Historical team result | **$79,168,928.88** public score for G17, the documented final academic schedule. |
| Local planning verification | **Five byte-identical frozen-order outputs**. Canonical G17 validation confirmed **59,117 circles**, zero uncovered original iron pipes, and completion in 2045 at **$185,394,202.26** in construction costs with future leaks disabled. |

The public score came from the historical evaluator. The local costs above measure construction with future leaks disabled. [XGBoost verification](results/xgboost_benchmark_verification.json) · [Frozen-order verification](results/frozen_order_replay.json) · [G17 baseline](results/g17_baseline.json)

## System architecture

![Amy Sim’s standalone benchmark was reproduced numerically. The team planning lane shows frozen leak timing and repair severity, the verified schedule replay, historical geometry that was not regenerated, and local validation of canonical G17.](results/figures/system_architecture.png)

## XGBoost methodology and temporal validation

The benchmark predicts a pipe's first recorded leak in a given year. The input is a pipe-year risk set that ends at the first recorded leak. Features are material, surface, straight-line length, and age. Categorical preprocessing is fitted within each training fold. The original model uses 100 trees, maximum depth 4, learning rate 0.10, positive-class weight 10, and seed 440. [Original implementation by Amy Sim](src/models/xgboost_predictions.py) · [Frozen configuration](configs/xgboost_benchmark.json)

Expanding-window evaluation covers **2023–2026**. For a test year (t), the raw estimator trains through (t-1). The calibrated procedure trains through (t-2), fits a logistic sigmoid on the preceding year's clipped probability logits, and applies that same frozen estimator and calibrator to year (t). Because the training windows differ, the comparison cannot isolate calibration alone.

| Procedure | Pooled Brier ↓ | Pooled log loss ↓ | Pooled average precision ↑ | Observed leaks | Expected leaks |
| --- | ---: | ---: | ---: | ---: | ---: |
| Raw XGBoost | 0.059042 | 0.218685 | 0.318501 | 8,586 | 17,725.25 |
| Calibrated procedure | 0.050613 | 0.198936 | 0.300773 | 8,586 | 7,105.53 |

The calibrated procedure had lower pooled Brier and log loss, and lower pooled average precision. In 2026 it also had higher log loss than the raw procedure. Earlier project work had already used 2026, so these results should be read as temporal evaluation with prior project exposure. [Per-fold and pooled evidence](results/xgboost_benchmark_verification.json)

![Per-year Brier score, log loss, and average precision for raw and calibrated XGBoost, with one point per temporal fold.](results/figures/xgboost_performance.png)

![Observed leaks and expected counts from raw and calibrated XGBoost for each evaluation year, 2023 through 2026.](results/figures/leak_counts.png)

## Construction planning and team contributions

- **Amy Sim** developed the standalone XGBoost leak classifier and its temporal validation and calibration workflow. The team evaluated its predictions alongside **Ryota Sato's CatBoost** and **Mar Nacianceno's LightGBM**. Their equal-weight ensemble is team work with separate evaluation evidence.
- **F168**, the team's survival-model stack, estimates when a pipe may leak. **CMS001** estimates conditional repair severity and combines CatBoost, mean-corrected log random forest, and mean-corrected log LightGBM contributions from **Takito Kobayashi, Anthony Fesenko, and Rion Oyama**. These two forecasts feed the academic planning pipeline. The standalone XGBoost benchmark follows a separate evaluation path.
- The team combined frozen F168 and CMS001 forecasts in `02_OVERLAP_CREDIT`, which prioritizes work using forecast risk, repair severity, construction cost, and overlap. Regional geometry studies refined circles through moves, splits, and same-year merges. G17 applies one additional same-year merge to its G08 predecessor.
- Validation uses full endpoint containment, annual budget carryover, and head-of-line blocking. The corrected construction charge is `100 + surface_rate * area**0.85 + 200 * unreplaced_length`, rounded at the work-unit level. [Construction rules](docs/construction_rules.md)

## Reproducibility and quality checks

The maintained validator and simulator use Decimal half-up rounding and integer cents for budget accounting. The official evaluator’s tie convention remains unverified. The earlier development suite passed **42 tests**. This portfolio package passed **13 tests**, including 10 asset-independent checks and three integrations using authorized local inputs.

The local frozen order completes in 2046 at **$192,907,258.31** without future leaks. This is a different schedule from canonical G17, which completes in 2045 under the same no-future-leak assumption. [Frozen-order receipt](results/frozen_order_replay.json) · [Canonical G17 receipt](results/g17_baseline.json)

## Quick Start

Start with the **10 asset-independent tests**. From this directory on Windows, use the verified Python 3.14.4 interpreter:

```powershell
python -m venv .venv/core
$core = Join-Path $PWD '.venv/core/Scripts/python.exe'
& $core -m pip install -r requirements/core.txt
& $core -B -m unittest discover -s tests -v
```

For the benchmark, frozen-order replay, or G17 validation, use the [workflow guide with complete command examples](docs/workflows.md) and the [authorized input contracts](data/INPUTS.md).

## Repository structure

| Directory | Contents |
| --- | --- |
| `configs/`, `data/` | Frozen benchmark configuration and authorized-input contracts |
| `src/`, `scripts/` | Shared construction accounting and portable workflow entry points |
| `notebooks/` | [Synthetic construction-cost example](notebooks/construction_cost_example.ipynb) |
| `tests/`, `requirements/` | Independent tests, external-asset integration tests, and dependency pins |
| `results/`, `docs/` | Aggregate verification evidence, figures, rules, and release documentation |

## Limitations and acknowledgments

This portfolio reproduces the frozen order and validates an existing G17 schedule. Several historical geometry scripts and full retraining inputs are unavailable, so generating G17 from raw inputs remains outside the verified scope. The official evaluator was not rerun, and private results are unverified. Restricted master data, the original frozen replay bundle, and submission geometry must be supplied through authorized local access. Amy Sim’s original XGBoost implementation is included and hash-verified before use.

Thanks to the Star Kingdom academic team for the model, geometry, and evaluation work. The owner authorized publication of the selected portfolio materials. The release excludes the restricted underlying assets. [Release checklist](docs/release_checklist.md)
