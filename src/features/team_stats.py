"""Aggregate the per-cup team snapshots into all-time career team statistics."""

from __future__ import annotations

import pandas as pd

from src.utils.country_utils import get_continent
from src.utils.logging_config import get_logger

logger = get_logger(__name__)


def build_team_stats(team_cup_history: pd.DataFrame) -> pd.DataFrame:
    """Aggregate :func:`build_team_cup_history` output into one row per team.

    Args:
        team_cup_history: Output of
            :func:`src.features.team_cup_history.build_team_cup_history`.

    Returns:
        One row per team with career totals: appearances, W/D/L, goals,
        goal difference, win rate ("aproveitamento"), titles, runner-ups,
        third/fourth places, and average goals scored/conceded per match.
    """
    grouped = team_cup_history.groupby("Team", observed=True)

    stats = grouped.agg(
        Participations=("Year", "nunique"),
        FirstAppearance=("Year", "min"),
        LastAppearance=("Year", "max"),
        MatchesPlayed=("MatchesPlayed", "sum"),
        Wins=("Wins", "sum"),
        Draws=("Draws", "sum"),
        Losses=("Losses", "sum"),
        GoalsFor=("GoalsFor", "sum"),
        GoalsAgainst=("GoalsAgainst", "sum"),
        Titles=("OfficialResult", lambda s: (s == "Champion").sum()),
        RunnerUps=("OfficialResult", lambda s: (s == "Runner-up").sum()),
        ThirdPlaces=("OfficialResult", lambda s: (s == "Third Place").sum()),
        FourthPlaces=("OfficialResult", lambda s: (s == "Fourth Place").sum()),
        SemifinalAppearances=(
            "FurthestStage",
            lambda s: s.isin(["Semi-finals", "Third Place Match", "Final"]).sum(),
        ),
        QuarterfinalAppearances=(
            "FurthestStage",
            lambda s: s.isin(
                ["Quarter-finals", "Semi-finals", "Third Place Match", "Final"]
            ).sum(),
        ),
        HostAppearances=("IsHost", "sum"),
    ).reset_index()

    stats["GoalDifference"] = stats["GoalsFor"] - stats["GoalsAgainst"]
    stats["WinRatePct"] = (stats["Wins"] / stats["MatchesPlayed"] * 100).round(2)
    stats["DrawRatePct"] = (stats["Draws"] / stats["MatchesPlayed"] * 100).round(2)
    stats["LossRatePct"] = (stats["Losses"] / stats["MatchesPlayed"] * 100).round(2)
    points = stats["Wins"] * 3 + stats["Draws"]
    stats["AproveitamentoPct"] = (points / (stats["MatchesPlayed"] * 3) * 100).round(2)
    stats["AvgGoalsForPerMatch"] = (stats["GoalsFor"] / stats["MatchesPlayed"]).round(3)
    stats["AvgGoalsAgainstPerMatch"] = (
        stats["GoalsAgainst"] / stats["MatchesPlayed"]
    ).round(3)

    stats["Continent"] = stats["Team"].map(get_continent)

    stats = stats.sort_values(
        ["Titles", "AproveitamentoPct"], ascending=[False, False]
    ).reset_index(drop=True)

    logger.info("Built team_stats: %d teams", len(stats))
    return stats
