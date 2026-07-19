"""Build the machine-learning feature set used to predict World Cup winners.

For every (Year, Team) appearance in the historical record we build a
feature row using **only information known before that tournament kicked
off** (career totals accumulated from prior editions, rolling form over
the last 3/5 cups, host status, years since last title, ...). The target
is whether that team went on to become champion of that specific edition.

This "as-of" construction is what prevents leakage: a team's stats *during*
the 2014 World Cup are never used to predict whether it wins the 2014
World Cup.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.utils.config import NEXT_WORLD_CUP_HOSTS, NEXT_WORLD_CUP_YEAR
from src.utils.country_utils import get_continent
from src.utils.logging_config import get_logger

logger = get_logger(__name__)

#: How many editions back "recent form" rolling windows look.
ROLLING_WINDOWS = (3, 5)

#: A team with no prior title gets this sentinel for "years since last title".
NO_TITLE_SENTINEL_YEARS = 100

FEATURE_COLUMNS: list[str] = [
    "ParticipationsBefore",
    "TitlesBefore",
    "RunnerUpsBefore",
    "ThirdPlacesBefore",
    "FourthPlacesBefore",
    "SemifinalsBefore",
    "QuarterfinalsBefore",
    "WinsBefore",
    "DrawsBefore",
    "LossesBefore",
    "MatchesPlayedBefore",
    "GoalsForBefore",
    "GoalsAgainstBefore",
    "GoalDifferenceBefore",
    "AvgGoalsForBefore",
    "AvgGoalsAgainstBefore",
    "WinRateBefore",
    "AproveitamentoBefore",
    "LastCupPointsPct",
    "RollingPointsPct3",
    "RollingPointsPct5",
    "RollingTitles3",
    "RollingTitles5",
    "TrendSlopeBefore",
    "YearsSinceLastTitle",
    "YearsSinceLastAppearance",
    "IsHost",
]


def _team_trend_slope(prior_years: np.ndarray, prior_points_pct: np.ndarray) -> float:
    if len(prior_years) < 3 or len(np.unique(prior_years)) < 2:
        return 0.0
    slope, _ = np.polyfit(prior_years.astype(float), prior_points_pct.astype(float), 1)
    return float(slope)


def _build_features_for_team(group: pd.DataFrame) -> pd.DataFrame:
    """Compute as-of "before this cup" features for one team's appearance history."""
    group = group.sort_values("Year").reset_index(drop=True)

    is_champion = (group["OfficialResult"] == "Champion").astype(int)
    is_runner_up = (group["OfficialResult"] == "Runner-up").astype(int)
    is_third = (group["OfficialResult"] == "Third Place").astype(int)
    is_fourth = (group["OfficialResult"] == "Fourth Place").astype(int)
    is_semifinal = group["FurthestStage"].isin(
        ["Semi-finals", "Third Place Match", "Final"]
    ).astype(int)
    is_quarterfinal = group["FurthestStage"].isin(
        ["Quarter-finals", "Semi-finals", "Third Place Match", "Final"]
    ).astype(int)

    def shifted_cumsum(series: pd.Series) -> pd.Series:
        return series.shift(fill_value=0).cumsum()

    participations_before = pd.Series(np.arange(len(group)), index=group.index)
    titles_before = shifted_cumsum(is_champion)
    runner_ups_before = shifted_cumsum(is_runner_up)
    thirds_before = shifted_cumsum(is_third)
    fourths_before = shifted_cumsum(is_fourth)
    semis_before = shifted_cumsum(is_semifinal)
    quarters_before = shifted_cumsum(is_quarterfinal)
    wins_before = shifted_cumsum(group["Wins"])
    draws_before = shifted_cumsum(group["Draws"])
    losses_before = shifted_cumsum(group["Losses"])
    matches_before = shifted_cumsum(group["MatchesPlayed"])
    goals_for_before = shifted_cumsum(group["GoalsFor"])
    goals_against_before = shifted_cumsum(group["GoalsAgainst"])
    points_before = shifted_cumsum(group["Points"])

    with np.errstate(divide="ignore", invalid="ignore"):
        avg_gf_before = (goals_for_before / matches_before).fillna(0.0)
        avg_ga_before = (goals_against_before / matches_before).fillna(0.0)
        win_rate_before = (wins_before / matches_before).fillna(0.0)
        aproveitamento_before = (points_before / (matches_before * 3) * 100).fillna(0.0)

    last_cup_points_pct = group["PointsPct"].shift(fill_value=0.0)
    rolling_3 = group["PointsPct"].shift().rolling(3, min_periods=1).mean().fillna(0.0)
    rolling_5 = group["PointsPct"].shift().rolling(5, min_periods=1).mean().fillna(0.0)
    rolling_titles_3 = is_champion.shift(fill_value=0).rolling(3, min_periods=1).sum()
    rolling_titles_5 = is_champion.shift(fill_value=0).rolling(5, min_periods=1).sum()

    trend_slopes = []
    years_since_title = []
    years_since_appearance = []
    years = group["Year"].to_numpy()
    for i in range(len(group)):
        prior_years = years[:i]
        prior_pts = group["PointsPct"].to_numpy()[:i]
        trend_slopes.append(_team_trend_slope(prior_years, prior_pts))

        prior_titles_years = years[:i][is_champion.to_numpy()[:i] == 1]
        if len(prior_titles_years):
            years_since_title.append(int(years[i] - prior_titles_years.max()))
        else:
            years_since_title.append(NO_TITLE_SENTINEL_YEARS)

        if i == 0:
            years_since_appearance.append(NO_TITLE_SENTINEL_YEARS)
        else:
            years_since_appearance.append(int(years[i] - years[i - 1]))

    out = group[["Year", "Team", "Continent", "IsHost", "OfficialResult"]].copy()
    out["ParticipationsBefore"] = participations_before
    out["TitlesBefore"] = titles_before
    out["RunnerUpsBefore"] = runner_ups_before
    out["ThirdPlacesBefore"] = thirds_before
    out["FourthPlacesBefore"] = fourths_before
    out["SemifinalsBefore"] = semis_before
    out["QuarterfinalsBefore"] = quarters_before
    out["WinsBefore"] = wins_before
    out["DrawsBefore"] = draws_before
    out["LossesBefore"] = losses_before
    out["MatchesPlayedBefore"] = matches_before
    out["GoalsForBefore"] = goals_for_before
    out["GoalsAgainstBefore"] = goals_against_before
    out["GoalDifferenceBefore"] = goals_for_before - goals_against_before
    out["AvgGoalsForBefore"] = avg_gf_before.round(3)
    out["AvgGoalsAgainstBefore"] = avg_ga_before.round(3)
    out["WinRateBefore"] = win_rate_before.round(4)
    out["AproveitamentoBefore"] = aproveitamento_before.round(2)
    out["LastCupPointsPct"] = last_cup_points_pct.round(2)
    out["RollingPointsPct3"] = rolling_3.round(2)
    out["RollingPointsPct5"] = rolling_5.round(2)
    out["RollingTitles3"] = rolling_titles_3
    out["RollingTitles5"] = rolling_titles_5
    out["TrendSlopeBefore"] = trend_slopes
    out["YearsSinceLastTitle"] = years_since_title
    out["YearsSinceLastAppearance"] = years_since_appearance

    return out


def build_ml_dataset(team_cup_history: pd.DataFrame) -> pd.DataFrame:
    """Build the leakage-free, per-(Year, Team) ML training dataset.

    Args:
        team_cup_history: Output of
            :func:`src.features.team_cup_history.build_team_cup_history`.

    Returns:
        One row per (Year, Team) appearance with pre-tournament historical
        features (:data:`FEATURE_COLUMNS`) and a binary ``IsChampion``
        target column.
    """
    parts = [
        _build_features_for_team(group)
        for _, group in team_cup_history.groupby("Team", observed=True)
    ]
    dataset = pd.concat(parts, ignore_index=True)
    dataset["IsChampion"] = (dataset["OfficialResult"] == "Champion").astype(int)
    dataset["IsHost"] = dataset["IsHost"].astype(int)
    dataset = dataset.sort_values(["Year", "Team"]).reset_index(drop=True)

    logger.info(
        "Built ML dataset: %d rows, %d positive (champion) labels",
        len(dataset),
        int(dataset["IsChampion"].sum()),
    )
    return dataset


def build_next_cup_candidates(
    team_cup_history: pd.DataFrame,
    next_year: int = NEXT_WORLD_CUP_YEAR,
    host_teams: tuple[str, ...] = NEXT_WORLD_CUP_HOSTS,
    recent_editions_window: int = 3,
) -> pd.DataFrame:
    """Build feature rows for the next (not-yet-played) World Cup.

    Candidate teams are those that appeared in at least one of the last
    ``recent_editions_window`` recorded editions -- a reasonable proxy for
    "likely to qualify again" given the historical dataset stops at 2014.

    Args:
        team_cup_history: Output of
            :func:`src.features.team_cup_history.build_team_cup_history`.
        next_year: Target year to build candidate features for.
        host_teams: Teams hosting the next edition (gets ``IsHost=1``).
        recent_editions_window: Number of most-recent editions used to
            define the candidate pool.

    Returns:
        Feature rows (same schema as :func:`build_ml_dataset`, minus the
        target) for every candidate team, "as of" just before ``next_year``.
    """
    recent_years = sorted(team_cup_history["Year"].unique())[-recent_editions_window:]
    candidate_teams = sorted(
        team_cup_history.loc[team_cup_history["Year"].isin(recent_years), "Team"].unique()
    )

    rows = []
    for team in candidate_teams:
        history = team_cup_history[team_cup_history["Team"] == team].sort_values("Year")
        future_row = pd.DataFrame(
            [
                {
                    "Year": next_year,
                    "Team": team,
                    "MatchesPlayed": 0,
                    "Wins": 0,
                    "Draws": 0,
                    "Losses": 0,
                    "GoalsFor": 0,
                    "GoalsAgainst": 0,
                    "GoalDifference": 0,
                    "Points": 0,
                    "WinRate": 0.0,
                    "PointsPct": 0.0,
                    "AvgGoalsFor": 0.0,
                    "AvgGoalsAgainst": 0.0,
                    "FurthestStage": "Group Stage",
                    "OfficialResult": "Unknown",
                    "IsHost": team in host_teams,
                    "Continent": get_continent(team),
                }
            ]
        )
        extended = pd.concat([history, future_row], ignore_index=True)
        feats = _build_features_for_team(extended)
        rows.append(feats.iloc[[-1]])

    candidates = pd.concat(rows, ignore_index=True)
    candidates = candidates.drop(columns=["OfficialResult"])
    candidates = candidates.sort_values("Team").reset_index(drop=True)

    logger.info(
        "Built %d candidate rows for the %d World Cup (host teams: %s)",
        len(candidates),
        next_year,
        ", ".join(host_teams),
    )
    return candidates
