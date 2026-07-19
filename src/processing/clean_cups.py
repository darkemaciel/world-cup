"""Cleaning pipeline for the tournament-level World Cup dataset."""

from __future__ import annotations

import pandas as pd

from src.utils.config import TEAM_NAME_MAPPING
from src.utils.country_utils import get_continent
from src.utils.logging_config import get_logger

logger = get_logger(__name__)

_NAME_COLUMNS = ("Country", "Winner", "Runners-Up", "Third", "Fourth")


def _standardize_name(name: object) -> object:
    if pd.isna(name):
        return name
    name = str(name).strip()
    return TEAM_NAME_MAPPING.get(name, name)


def _parse_attendance(value: object) -> float:
    """Parse European-style dot-thousands-separated attendance figures.

    Examples: ``"1.045.246"`` -> ``1045246``.
    """
    if pd.isna(value):
        return float("nan")
    cleaned = str(value).strip().replace(".", "").replace(",", "")
    try:
        return float(cleaned)
    except ValueError:
        logger.warning("Could not parse attendance value: %r", value)
        return float("nan")


def _host_continent(country: str) -> str:
    """Resolve host continent, handling co-hosted editions like 'Korea/Japan'."""
    first_host = country.split("/")[0].strip()
    return get_continent(_standardize_name(first_host))


def clean_cups(raw_cups: pd.DataFrame) -> pd.DataFrame:
    """Clean the raw tournament-level DataFrame into an analysis-ready dataset.

    Args:
        raw_cups: Output of :func:`src.ingestion.load_data.load_world_cups`.

    Returns:
        Cleaned DataFrame, one row per World Cup edition.
    """
    df = raw_cups.copy()

    str_cols = df.select_dtypes(include=["object", "str"]).columns
    for col in str_cols:
        df[col] = df[col].astype(str).str.strip()

    for col in _NAME_COLUMNS:
        df[col] = df[col].apply(_standardize_name)

    df["Attendance"] = df["Attendance"].apply(_parse_attendance)
    df["Year"] = df["Year"].astype(int)
    for col in ("GoalsScored", "QualifiedTeams", "MatchesPlayed"):
        df[col] = pd.to_numeric(df[col], errors="coerce").astype(int)

    df["IsCoHosted"] = df["Country"].str.contains("/")
    df["HostContinent"] = df["Country"].apply(_host_continent)
    df["AverageGoalsPerMatch"] = (df["GoalsScored"] / df["MatchesPlayed"]).round(3)
    df["AverageAttendancePerMatch"] = (df["Attendance"] / df["MatchesPlayed"]).round(1)

    before = len(df)
    df = df.drop_duplicates(subset=["Year"], keep="first")
    if len(df) != before:
        logger.warning("Dropped %d duplicate tournament-year rows", before - len(df))

    invalid_years = df[(df["Year"] < 1930) | (df["Year"] > 2100)]
    if len(invalid_years):
        logger.warning("Dropping %d rows with invalid Year", len(invalid_years))
        df = df.drop(index=invalid_years.index)

    df = df.sort_values("Year").reset_index(drop=True)
    logger.info("Cups cleaning complete -> %d tournament editions", len(df))
    return df
