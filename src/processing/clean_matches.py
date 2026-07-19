"""Cleaning pipeline for the match-level World Cup dataset.

Raw data quality issues handled here:
    * ~3720 fully-empty trailing rows (padding artifact of the source file)
    * 16 fully-duplicated 2014 matches (duplicate ``MatchID``)
    * A scraping artifact prefixing some city/country names with ``rn">``
    * Mojibake-corrupted accented characters in team, stadium, and city names
    * Free-text ``Datetime`` and ``Win conditions`` columns
    * Inconsistent ``Stage`` labels across eras (e.g. many different group
      naming schemes)
"""

from __future__ import annotations

import pandas as pd

from src.utils.config import TEAM_NAME_MAPPING
from src.utils.country_utils import get_continent
from src.utils.logging_config import get_logger

logger = get_logger(__name__)

_CITY_PREFIX_BUG = 'rn">'

#: The source scrape replaced accented characters with U+FFFD and uppercased
#: the following letter (e.g. "Düsseldorf" -> "D�Sseldorf"). Team names have
#: their own mapping in ``TEAM_NAME_MAPPING``; these cover the affected
#: ``Stadium`` and ``City`` values.
_STADIUM_NAME_FIXES: dict[str, str] = {
    "Estadio Jos� Mar�a Minella": "Estadio José María Minella",
    "Estadio Municipal de Bala�dos": "Estadio Municipal de Balaídos",
    "Estadio Ol�mpico Chateau Carreras": "Estadio Olímpico Chateau Carreras",
    "Estadio Ol�mpico Universitario": "Estadio Olímpico Universitario",
    "Maracan� - Est�dio Jornalista M�rio Filho": "Maracanã - Estádio Jornalista Mário Filho",
    "Nou Camp - Estadio Le�n": "Nou Camp - Estadio León",
    "Stade V�lodrome": "Stade Vélodrome",
}

_CITY_NAME_FIXES: dict[str, str] = {
    "D�Sseldorf": "Düsseldorf",
    "La Coru�A": "La Coruña",
    "Malm�": "Malmö",
    "Norrk�Ping": "Norrköping",
}

#: Collapse era-specific group labels into a small set of stable round names.
_STAGE_NORMALIZATION: dict[str, str] = {
    "Preliminary round": "Group Stage",
    "First round": "Group Stage",
    "Group 1": "Group Stage",
    "Group 2": "Group Stage",
    "Group 3": "Group Stage",
    "Group 4": "Group Stage",
    "Group 5": "Group Stage",
    "Group 6": "Group Stage",
    "Group A": "Group Stage",
    "Group B": "Group Stage",
    "Group C": "Group Stage",
    "Group D": "Group Stage",
    "Group E": "Group Stage",
    "Group F": "Group Stage",
    "Group G": "Group Stage",
    "Group H": "Group Stage",
    "Round of 16": "Round of 16",
    "Quarter-finals": "Quarter-finals",
    "Semi-finals": "Semi-finals",
    "Match for third place": "Third Place Match",
    "Play-off for third place": "Third Place Match",
    "Third place": "Third Place Match",
    "Final": "Final",
}

#: Order used for chronological/severity sorting of the normalized stages.
STAGE_ORDER: list[str] = [
    "Group Stage",
    "Round of 16",
    "Quarter-finals",
    "Semi-finals",
    "Third Place Match",
    "Final",
]


def _strip_string_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Trim leading/trailing whitespace from every string column."""
    str_cols = df.select_dtypes(include="object").columns.union(
        df.select_dtypes(include="str").columns
    )
    for col in str_cols:
        df[col] = df[col].astype(str).str.strip().replace({"nan": pd.NA, "": pd.NA})
    return df


def _standardize_team_name(name: object) -> object:
    if pd.isna(name):
        return name
    name = str(name).strip()
    return TEAM_NAME_MAPPING.get(name, name)


def _parse_win_conditions(text: object) -> tuple[bool, bool]:
    """Derive (went_to_extra_time, decided_on_penalties) from free text."""
    if pd.isna(text) or not str(text).strip():
        return False, False
    text_lower = str(text).lower()
    penalties = "penalties" in text_lower
    extra_time = "extra time" in text_lower or penalties
    return extra_time, penalties


def clean_matches(raw_matches: pd.DataFrame) -> pd.DataFrame:
    """Clean the raw match-level DataFrame into an analysis-ready dataset.

    Args:
        raw_matches: Output of :func:`src.ingestion.load_data.load_matches`.

    Returns:
        Cleaned DataFrame, one validated row per match, with standardized
        team names, parsed dates, numeric types, and derived result columns.
    """
    df = raw_matches.copy()

    df = df.dropna(subset=["Year"])
    logger.info("Dropped empty padding rows -> %d rows remain", len(df))

    df = _strip_string_columns(df)

    before = len(df)
    df = df.drop_duplicates(subset=["MatchID"], keep="first")
    logger.info("Dropped %d duplicate MatchID rows", before - len(df))

    df["City"] = df["City"].str.replace(_CITY_PREFIX_BUG, "", regex=False).str.strip()
    df["City"] = df["City"].replace(_CITY_NAME_FIXES)
    df["Stadium"] = df["Stadium"].replace(_STADIUM_NAME_FIXES)
    for col in ("Home Team Name", "Away Team Name"):
        df[col] = df[col].apply(_standardize_team_name)

    df["Year"] = df["Year"].astype(int)
    for col in ("Home Team Goals", "Away Team Goals", "Half-time Home Goals", "Half-time Away Goals"):
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)
    df["Attendance"] = pd.to_numeric(df["Attendance"], errors="coerce")
    df["RoundID"] = pd.to_numeric(df["RoundID"], errors="coerce").astype("Int64")
    df["MatchID"] = pd.to_numeric(df["MatchID"], errors="coerce").astype("Int64")

    df["MatchDatetime"] = pd.to_datetime(
        df["Datetime"], format="%d %b %Y - %H:%M", errors="coerce"
    )
    still_missing = df["MatchDatetime"].isna()
    if still_missing.any():
        # A handful of rows spell the month out in full (e.g. "17 June 1970")
        # instead of the abbreviated form used everywhere else.
        df.loc[still_missing, "MatchDatetime"] = pd.to_datetime(
            df.loc[still_missing, "Datetime"], format="%d %B %Y - %H:%M", errors="coerce"
        )
    n_bad_dates = df["MatchDatetime"].isna().sum()
    if n_bad_dates:
        logger.warning("%d matches have an unparseable Datetime value", n_bad_dates)

    df["Stage"] = df["Stage"].map(_STAGE_NORMALIZATION).fillna(df["Stage"])
    df["Stage"] = pd.Categorical(df["Stage"], categories=STAGE_ORDER, ordered=True)

    if df.empty:
        df["WentToExtraTime"] = pd.Series(dtype=bool)
        df["DecidedOnPenalties"] = pd.Series(dtype=bool)
    else:
        extra_time, penalties = zip(*df["Win conditions"].map(_parse_win_conditions))
        df["WentToExtraTime"] = extra_time
        df["DecidedOnPenalties"] = penalties

    df["TotalGoals"] = df["Home Team Goals"] + df["Away Team Goals"]
    df["GoalDifference"] = df["Home Team Goals"] - df["Away Team Goals"]
    df["Result"] = pd.Series(
        [
            "Home Win" if gd > 0 else "Away Win" if gd < 0 else "Draw"
            for gd in df["GoalDifference"]
        ],
        index=df.index,
    )
    df["Winner"] = [
        home if res == "Home Win" else away if res == "Away Win" else pd.NA
        for home, away, res in zip(df["Home Team Name"], df["Away Team Name"], df["Result"])
    ]
    df["Loser"] = [
        away if res == "Home Win" else home if res == "Away Win" else pd.NA
        for home, away, res in zip(df["Home Team Name"], df["Away Team Name"], df["Result"])
    ]

    df["HomeContinent"] = df["Home Team Name"].map(get_continent)
    df["AwayContinent"] = df["Away Team Name"].map(get_continent)

    invalid_goals = df[(df["Home Team Goals"] < 0) | (df["Away Team Goals"] < 0)]
    if len(invalid_goals):
        logger.warning("Dropping %d matches with negative goal counts", len(invalid_goals))
        df = df.drop(index=invalid_goals.index)

    keep_cols = [
        "Year",
        "MatchDatetime",
        "Stage",
        "Stadium",
        "City",
        "Home Team Name",
        "Home Team Goals",
        "Away Team Goals",
        "Away Team Name",
        "TotalGoals",
        "GoalDifference",
        "Result",
        "Winner",
        "Loser",
        "WentToExtraTime",
        "DecidedOnPenalties",
        "Attendance",
        "Half-time Home Goals",
        "Half-time Away Goals",
        "HomeContinent",
        "AwayContinent",
        "RoundID",
        "MatchID",
        "Home Team Initials",
        "Away Team Initials",
    ]
    df = df[keep_cols].sort_values(["Year", "MatchDatetime"]).reset_index(drop=True)

    logger.info("Matches cleaning complete -> %d validated matches", len(df))
    return df
