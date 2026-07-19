"""Cached readers for every processed/model artifact used by the dashboard.

Every Dash page imports from here instead of calling ``pd.read_csv``
directly, so repeated callback invocations don't re-hit disk. All loaders
are no-argument and memoized with :func:`functools.lru_cache`, which is
sufficient here because these files only change when the ETL/feature/model
pipelines are re-run manually (a full process restart picks up new data).
"""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

import pandas as pd
from joblib import load

from src.features.insights import InsightsBundle, generate_all_insights
from src.features.trends import compute_team_evolution, goals_trend
from src.processing.clean_matches import STAGE_ORDER
from src.utils.config import (
    CUP_STATS_FILE,
    MODEL_COMPARISON_FILE,
    MODEL_METADATA_FILE,
    PREDICTIONS_FILE,
    PROCESSED_CUPS_FILE,
    PROCESSED_MATCHES_FILE,
    SHAP_VALUES_FILE,
    TEAM_CUP_HISTORY_FILE,
    TEAM_STATS_FILE,
)
from src.utils.i18n import translate_continent, translate_result, translate_stage, translate_team


@lru_cache(maxsize=1)
def load_cups() -> pd.DataFrame:
    """Load the cleaned tournament-level dataset."""
    df = pd.read_csv(PROCESSED_CUPS_FILE)
    df["CountryDisplay"] = df["Country"].apply(
        lambda c: "/".join(translate_team(part.strip()) for part in str(c).split("/"))
    )
    return df


@lru_cache(maxsize=1)
def load_matches() -> pd.DataFrame:
    """Load the cleaned match-level dataset with the Stage categorical restored."""
    df = pd.read_csv(PROCESSED_MATCHES_FILE, parse_dates=["MatchDatetime"])
    df["Stage"] = pd.Categorical(df["Stage"], categories=STAGE_ORDER, ordered=True)
    df["StageDisplay"] = df["Stage"].astype(str).map(translate_stage)
    df["HomeTeamDisplay"] = df["Home Team Name"].map(translate_team)
    df["AwayTeamDisplay"] = df["Away Team Name"].map(translate_team)
    df["ResultDisplay"] = df["Result"].map(translate_result)
    return df


@lru_cache(maxsize=1)
def load_team_stats() -> pd.DataFrame:
    """Load career team statistics with Portuguese display columns added."""
    df = pd.read_csv(TEAM_STATS_FILE)
    df["TeamDisplay"] = df["Team"].map(translate_team)
    df["ContinentDisplay"] = df["Continent"].map(translate_continent)
    return df


@lru_cache(maxsize=1)
def load_team_cup_history() -> pd.DataFrame:
    """Load the (Year, Team) per-edition performance table."""
    df = pd.read_csv(TEAM_CUP_HISTORY_FILE)
    df["TeamDisplay"] = df["Team"].map(translate_team)
    df["ContinentDisplay"] = df["Continent"].map(translate_continent)
    df["OfficialResultDisplay"] = df["OfficialResult"].map(translate_result)
    df["FurthestStageDisplay"] = df["FurthestStage"].map(translate_stage)
    return df


@lru_cache(maxsize=1)
def load_cup_stats() -> pd.DataFrame:
    """Load tournament-level stats enriched with match-derived cross-checks."""
    df = pd.read_csv(CUP_STATS_FILE)
    df["CountryDisplay"] = df["Country"].apply(
        lambda c: "/".join(translate_team(part.strip()) for part in str(c).split("/"))
    )
    df["HostContinentDisplay"] = df["HostContinent"].map(translate_continent)
    return df


@lru_cache(maxsize=1)
def load_predictions() -> pd.DataFrame:
    """Load the next World Cup champion probability ranking."""
    df = pd.read_csv(PREDICTIONS_FILE)
    df["ContinentDisplay"] = df["Continent"].map(translate_continent)
    return df


@lru_cache(maxsize=1)
def load_model_comparison() -> pd.DataFrame:
    """Load the cross-validated metrics comparison across candidate models."""
    return pd.read_csv(MODEL_COMPARISON_FILE)


@lru_cache(maxsize=1)
def load_model_metadata() -> dict[str, Any]:
    """Load the winning model's metadata (params, metrics, feature importance)."""
    with open(MODEL_METADATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


@lru_cache(maxsize=1)
def load_shap_bundle() -> dict[str, Any]:
    """Load the persisted SHAP values/feature matrix for the winning model."""
    return load(SHAP_VALUES_FILE)


@lru_cache(maxsize=1)
def load_insights() -> InsightsBundle:
    """Compute (once) the full automated EDA insights bundle, narrated in Portuguese."""
    return generate_all_insights(
        load_team_stats(),
        load_team_cup_history(),
        load_cup_stats(),
        load_matches(),
        team_label_fn=translate_team,
    )


@lru_cache(maxsize=1)
def load_team_evolution() -> pd.DataFrame:
    """Compute (once) the team performance-trend table."""
    df = compute_team_evolution(load_team_cup_history())
    df["TeamDisplay"] = df["Team"].map(translate_team)
    return df


@lru_cache(maxsize=1)
def load_goals_trend() -> pd.DataFrame:
    """Compute (once) the goals-per-match evolution table."""
    return goals_trend(load_cup_stats())
