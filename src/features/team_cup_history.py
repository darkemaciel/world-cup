"""Build the team-per-tournament snapshot table.

This is the central building block for both the EDA layer and the ML
feature set: one row per (Year, Team) combination, describing exactly how
that team performed in that single World Cup edition.
"""

from __future__ import annotations

import pandas as pd

from src.processing.clean_matches import STAGE_ORDER
from src.utils.country_utils import get_continent
from src.utils.logging_config import get_logger

logger = get_logger(__name__)

#: Official podium result derived from WorldCups.csv, in descending order.
_OFFICIAL_RESULT_COLUMNS = {
    "Winner": "Champion",
    "Runners-Up": "Runner-up",
    "Third": "Third Place",
    "Fourth": "Fourth Place",
}


def _team_matches_long(matches: pd.DataFrame) -> pd.DataFrame:
    """Reshape home/away match rows into one row per (team, match)."""
    home = matches.rename(
        columns={
            "Home Team Name": "Team",
            "Away Team Name": "Opponent",
            "Home Team Goals": "GoalsFor",
            "Away Team Goals": "GoalsAgainst",
        }
    ).copy()
    home["IsHomeSide"] = True

    away = matches.rename(
        columns={
            "Away Team Name": "Team",
            "Home Team Name": "Opponent",
            "Away Team Goals": "GoalsFor",
            "Home Team Goals": "GoalsAgainst",
        }
    ).copy()
    away["IsHomeSide"] = False

    cols = [
        "Year",
        "Stage",
        "Team",
        "Opponent",
        "GoalsFor",
        "GoalsAgainst",
        "IsHomeSide",
        "Winner",
    ]
    long_df = pd.concat([home[cols], away[cols]], ignore_index=True)

    long_df["MatchOutcome"] = "Draw"
    long_df.loc[long_df["Winner"] == long_df["Team"], "MatchOutcome"] = "Win"
    long_df.loc[
        (long_df["Winner"].notna()) & (long_df["Winner"] != long_df["Team"]),
        "MatchOutcome",
    ] = "Loss"
    return long_df


def _furthest_stage(stages: pd.Series) -> str:
    """Return the highest (deepest) stage reached from a set of stage labels."""
    ordered = [s for s in STAGE_ORDER if s in set(stages)]
    return ordered[-1] if ordered else stages.iloc[0]


def _official_results(cups: pd.DataFrame) -> pd.DataFrame:
    """Long-format (Year, Team, OfficialResult) table from WorldCups.csv."""
    frames = []
    for col, label in _OFFICIAL_RESULT_COLUMNS.items():
        sub = cups[["Year", col]].rename(columns={col: "Team"})
        sub["OfficialResult"] = label
        frames.append(sub)
    return pd.concat(frames, ignore_index=True)


def _host_teams(cups: pd.DataFrame) -> set[tuple[int, str]]:
    """Return {(year, team)} pairs for host nations, splitting co-hosted editions."""
    pairs: set[tuple[int, str]] = set()
    for _, row in cups.iterrows():
        for host in str(row["Country"]).split("/"):
            pairs.add((int(row["Year"]), host.strip()))
    return pairs


def build_team_cup_history(matches: pd.DataFrame, cups: pd.DataFrame) -> pd.DataFrame:
    """Build a (Year, Team) grain performance table.

    Args:
        matches: Cleaned match-level DataFrame from
            :func:`src.processing.clean_matches.clean_matches`.
        cups: Cleaned tournament-level DataFrame from
            :func:`src.processing.clean_cups.clean_cups`.

    Returns:
        One row per team per World Cup edition it played in, with match
        aggregates, furthest stage reached, official podium result, and
        host-nation flag.
    """
    long_df = _team_matches_long(matches)

    grouped = long_df.groupby(["Year", "Team"], observed=True)
    agg = grouped.agg(
        MatchesPlayed=("MatchOutcome", "size"),
        Wins=("MatchOutcome", lambda s: (s == "Win").sum()),
        Draws=("MatchOutcome", lambda s: (s == "Draw").sum()),
        Losses=("MatchOutcome", lambda s: (s == "Loss").sum()),
        GoalsFor=("GoalsFor", "sum"),
        GoalsAgainst=("GoalsAgainst", "sum"),
        FurthestStage=("Stage", _furthest_stage),
    ).reset_index()

    agg["GoalDifference"] = agg["GoalsFor"] - agg["GoalsAgainst"]
    agg["Points"] = agg["Wins"] * 3 + agg["Draws"]
    agg["WinRate"] = (agg["Wins"] / agg["MatchesPlayed"]).round(4)
    agg["PointsPct"] = (agg["Points"] / (agg["MatchesPlayed"] * 3) * 100).round(2)
    agg["AvgGoalsFor"] = (agg["GoalsFor"] / agg["MatchesPlayed"]).round(3)
    agg["AvgGoalsAgainst"] = (agg["GoalsAgainst"] / agg["MatchesPlayed"]).round(3)

    official = _official_results(cups)
    agg = agg.merge(official, on=["Year", "Team"], how="left")
    agg["OfficialResult"] = agg["OfficialResult"].fillna("Eliminated")

    host_pairs = _host_teams(cups)
    agg["IsHost"] = agg.apply(lambda r: (int(r["Year"]), r["Team"]) in host_pairs, axis=1)

    agg["Continent"] = agg["Team"].map(get_continent)

    agg = agg.sort_values(["Team", "Year"]).reset_index(drop=True)
    logger.info(
        "Built team_cup_history: %d team-tournament rows across %d teams",
        len(agg),
        agg["Team"].nunique(),
    )
    return agg
