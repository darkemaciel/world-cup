"""Tournament-level ("per Copa") feature enrichment."""

from __future__ import annotations

import pandas as pd

from src.utils.logging_config import get_logger

logger = get_logger(__name__)


def build_cup_stats(cups: pd.DataFrame, matches: pd.DataFrame) -> pd.DataFrame:
    """Enrich the cleaned tournament table with match-derived cross-checks.

    Args:
        cups: Cleaned tournament-level DataFrame.
        matches: Cleaned match-level DataFrame.

    Returns:
        ``cups`` with additional columns: actual number of distinct teams
        that played (cross-checked against ``QualifiedTeams``), actual
        matches played, and total/average goals recomputed from match data.
    """
    df = cups.copy()

    by_year = matches.groupby("Year", observed=True)
    teams_per_year = by_year.apply(
        lambda g: pd.Series(g["Home Team Name"].tolist() + g["Away Team Name"].tolist())
        .nunique(),
        include_groups=False,
    )
    matches_per_year = by_year.size()
    goals_per_year = by_year["TotalGoals"].sum()
    attendance_per_year = by_year["Attendance"].sum()

    df["ActualTeamsCount"] = df["Year"].map(teams_per_year)
    df["ActualMatchesPlayed"] = df["Year"].map(matches_per_year)
    df["ActualGoalsScored"] = df["Year"].map(goals_per_year)
    df["ActualTotalAttendance"] = df["Year"].map(attendance_per_year)

    df["GoalsPerMatchTrendRank"] = df["AverageGoalsPerMatch"].rank(ascending=False).astype(int)

    logger.info("Built cup_stats: %d tournament editions enriched", len(df))
    return df
