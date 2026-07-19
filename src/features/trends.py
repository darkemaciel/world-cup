"""Temporal trend analysis: goal evolution and team evolution over time."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.utils.logging_config import get_logger

logger = get_logger(__name__)

MIN_APPEARANCES_FOR_TREND = 3


def goals_trend(cup_stats: pd.DataFrame) -> pd.DataFrame:
    """Return the goals-per-match evolution across editions, oldest first.

    Args:
        cup_stats: Output of :func:`src.features.cup_stats.build_cup_stats`.

    Returns:
        Subset of columns needed to plot the goals-per-match and
        attendance trend lines, sorted by year.
    """
    cols = [
        "Year",
        "GoalsScored",
        "MatchesPlayed",
        "AverageGoalsPerMatch",
        "QualifiedTeams",
        "Attendance",
        "AverageAttendancePerMatch",
    ]
    return cup_stats[cols].sort_values("Year").reset_index(drop=True)


def _linear_trend_slope(years: pd.Series, values: pd.Series) -> float:
    """Slope of a simple least-squares fit of ``values`` against ``years``."""
    if len(years) < 2 or years.nunique() < 2:
        return 0.0
    slope, _ = np.polyfit(years.astype(float), values.astype(float), 1)
    return float(slope)


def compute_team_evolution(team_cup_history: pd.DataFrame) -> pd.DataFrame:
    """Rank teams by performance trend (improving vs. declining) over time.

    A team's performance in each cup is measured by points-per-match
    ("PointsPct"). We fit a simple linear trend of that metric against the
    tournament year; a positive slope means the team has been improving
    across its World Cup history, negative means declining.

    Args:
        team_cup_history: Output of
            :func:`src.features.team_cup_history.build_team_cup_history`.

    Returns:
        One row per team (with at least
        :data:`MIN_APPEARANCES_FOR_TREND` appearances) containing the
        trend slope, first/last performance, and appearance count, sorted
        from most-improved to most-declined.
    """
    records = []
    for team, group in team_cup_history.groupby("Team", observed=True):
        group = group.sort_values("Year")
        if group["Year"].nunique() < MIN_APPEARANCES_FOR_TREND:
            continue
        slope = _linear_trend_slope(group["Year"], group["PointsPct"])
        records.append(
            {
                "Team": team,
                "Appearances": group["Year"].nunique(),
                "FirstCupPointsPct": group["PointsPct"].iloc[0],
                "LastCupPointsPct": group["PointsPct"].iloc[-1],
                "AveragePointsPct": round(group["PointsPct"].mean(), 2),
                "TrendSlope": round(slope, 4),
                "FirstAppearance": int(group["Year"].min()),
                "LastAppearance": int(group["Year"].max()),
            }
        )

    trend_df = pd.DataFrame(records).sort_values("TrendSlope", ascending=False).reset_index(
        drop=True
    )
    logger.info(
        "Computed team evolution trend for %d teams (min %d appearances)",
        len(trend_df),
        MIN_APPEARANCES_FOR_TREND,
    )
    return trend_df
