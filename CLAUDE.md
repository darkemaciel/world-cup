# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

FIFA World Cup Analytics — an ETL + feature engineering + ML + Dash dashboard pipeline over the historical FIFA World Cup dataset (1930–2014, from `data/raw/`). Dashboard UI, chart titles, and generated narrative text are all in **Portuguese**; code, docstrings, comments, and internal data (canonical team/country names) stay in **English**. See `README.md` for the full project write-up (architecture diagram, model results, dashboard page descriptions).

## Environment & commands

Python 3.14, venv at `.venv/`.

```bash
# Bash (Git Bash)
source .venv/Scripts/activate
```
```powershell
# PowerShell
.venv\Scripts\Activate.ps1
```

Install: `pip install -r requirements.txt`

### Pipeline (must be run in this order — each stage reads the previous stage's output from disk)

```bash
python -m src.processing.run_etl          # raw CSVs -> data/processed/*_clean.csv
python -m src.features.build_features      # -> data/processed/{team_stats,team_cup_history,cup_stats}.csv
python -m src.features.build_ml_dataset    # -> data/processed/{ml_dataset,next_cup_candidates}.csv
python -m src.models.train                 # -> models/{best_model.joblib,model_metadata.json,model_comparison.csv,shap_values.joblib}
python -m src.models.predict               # -> data/processed/next_cup_predictions.csv
```

Re-run a stage any time its inputs or logic change; downstream stages will pick up the new CSVs on their next run (no auto-detection of staleness — this is a manual batch pipeline, not an orchestrated DAG).

### Dashboard

```bash
python app.py   # http://127.0.0.1:8050
```

`app.py` will fail to start if the `models/` and `data/processed/` artifacts above don't exist yet — run the pipeline first.

### Notebook

```bash
python -m ipykernel install --user --name worldcup --display-name "Python 3 (worldcup)"
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.kernel_name=worldcup notebooks/01_eda.ipynb
```

### Tests

`tests/` currently only contains `__init__.py` — no test suite exists yet. When adding tests, use `pytest` (not yet in `requirements.txt`).

## Architecture

### Pipeline layering (strict — do not skip or collapse layers)

```
src/ingestion   -> reads raw CSVs, validates required columns exist. No cleaning logic.
src/processing  -> clean_cups.py / clean_matches.py: dedup, name standardization, type coercion,
                   date parsing. Writes data/processed/*_clean.csv. Never reads raw CSVs from
                   anywhere except src/ingestion.
src/features    -> team_cup_history.py (the central (Year, Team) grain table) feeds
                   team_stats.py, cup_stats.py, trends.py, insights.py, and ml_features.py.
                   Never parses raw text; only aggregates the already-cleaned processed CSVs.
src/models      -> model_configs.py (estimator registry + Optuna search spaces), train.py
                   (CV + tuning + selection), evaluate.py (metrics incl. the custom
                   champion-hit-rate), explain.py (SHAP/feature importance), predict.py
                   (next-cup ranking + bootstrap CI + SHAP-based justification text).
src/visualization -> theme.py (dark Plotly template + validated 8-color categorical palette,
                   DO NOT reorder — order is the colorblind-safety mechanism) + charts.py
                   (generic reusable builders) + specialty.py (gauge/choropleth/SHAP/sankey,
                   one-off figures not worth generalizing) + geo.py (team name -> ISO3).
src/dashboard   -> data_loader.py (every page reads through here, all loaders are
                   @lru_cache(maxsize=1) no-arg functions — never call pd.read_csv directly
                   in a page), data_transforms.py, components/, pages/ (one file per page,
                   dash.register_page at import time).
```

### Data-leakage-free ML feature construction

`src/features/ml_features.py::build_ml_dataset` is the one place where correctness is easy to
break silently. For every `(Year, Team)` row, every feature must be computed from **strictly
prior** editions only (`shift()` before `cumsum()`/`rolling()`), so a team's in-tournament stats
are never used to predict whether it wins that same tournament. `IsHost` is the only feature
that's legitimately known before the tournament starts (hosts are announced years in advance).
`build_next_cup_candidates` extends this same per-team history one row into the future (2026,
hosts from `NEXT_WORLD_CUP_HOSTS` in `src/utils/config.py`) to build the live prediction input.

### Model selection & evaluation

`src/models/train.py` trains 5 model families (LogisticRegression, RandomForest, XGBoost,
LightGBM, CatBoost) under `StratifiedGroupKFold` grouped by `Year` (so a single World Cup's
participant pool never splits across train/test folds), tunes each with Optuna maximizing
out-of-fold ROC AUC, then picks the winner by ROC AUC (tie-break: top-1 champion-hit-rate).
Because the positive class is ~4.7% of rows by construction (one champion per cup), plain
accuracy is close to meaningless — `src/models/evaluate.py::champion_hit_rate` (did the model
rank the true champion in the top-1/top-3 of that cup's participants) is the metric that
actually matters here, and the decision threshold is tuned to maximize F1 rather than fixed at 0.5.

### Dashboard conventions

- Multi-page via Dash's built-in `use_pages=True` / `dash.page_registry` (not a hand-rolled
  router). `app.py` points `pages_folder` at an **absolute** path built from
  `src.utils.config.PROJECT_ROOT` — a relative path breaks depending on the launch cwd.
  `src/dashboard/components/sidebar.py` builds nav links by iterating `dash.page_registry`.
- Component ids live centrally in `src/dashboard/ids.py` — Dash callbacks are registered
  globally across all pages even though only one page's layout is mounted at a time, so a
  duplicate id string in two different page files is a silent collision. Always add new
  interactive component ids there rather than inlining string literals in a page module.
- CSV export: `dcc.Download` + `dcc.send_data_frame`, one small callback per exportable
  table/page. PNG export: Plotly's built-in modebar camera icon via the shared
  `src/dashboard/components/graph_config.py::GRAPH_CONFIG` (no server-side kaleido round trip
  for interactive exports — kaleido is only used if a batch report script is added later).
- Every chart must go through `src/visualization/theme.py::apply_common_layout` (generic
  builders in `charts.py` already do this internally) so the dark theme and palette stay
  consistent; never set `paper_bgcolor`/`colorway`/etc. ad hoc inside a page file.

### Portuguese display layer (`src/utils/i18n.py`)

All processed data and feature/ML modules use canonical **English** team/continent/stage names
(matches the raw dataset, keeps future joins with external sources like FIFA/Elo rankings
straightforward). Translation to Portuguese happens only at the presentation boundary:
`src/dashboard/data_loader.py` adds `*Display` columns (`TeamDisplay`, `ContinentDisplay`, ...)
right after reading each CSV, and `src/features/insights.py::generate_all_insights` accepts an
optional `team_label_fn` (wired to `translate_team` in `data_loader.load_insights`) used only
when composing narrative sentences — the function itself stays language-agnostic. When adding a
new page or chart, translate at this boundary; never hardcode Portuguese strings into `src/features/`
or `src/models/`.

### Known raw-data quirks already handled in `src/processing/`

`WorldCupMatches.csv` has ~3720 fully-empty padding rows and 16 exact-duplicate 2014 match rows
(dropped in `clean_matches.py`); some country/city fields carry an `rn">` scraping-artifact
prefix and a mojibake-corrupted `Côte d'Ivoire` entry (fixed via `TEAM_NAME_MAPPING` in
`src/utils/config.py`); `Datetime` mixes abbreviated and full month names (`clean_matches.py`
tries both `%b` and `%B` formats); `WorldCups.csv` attendance uses European
dot-as-thousands-separator formatting (`"1.045.246"`). If you touch the raw CSVs or see parsing
warnings in `logs/pipeline.log`, check these known cases first before assuming new corruption.
