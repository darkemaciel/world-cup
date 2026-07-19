"""Automated exploratory-analysis insights.

Each function answers one of the project's core analytical questions and
returns a small, dashboard/notebook-ready DataFrame or scalar summary. A
single :func:`generate_all_insights` entry point assembles all of them plus
a human-readable narrative, so the same logic backs both the Jupyter
notebook and the Dash "Insights" page.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

import numpy as np
import pandas as pd

from src.features.trends import compute_team_evolution
from src.utils.logging_config import get_logger

logger = get_logger(__name__)

MIN_MATCHES_FOR_WIN_RATE = 10
TOP_N = 10


@dataclass
class InsightsBundle:
    """Container for every pre-computed EDA artifact, plus narrative text."""

    top_champions: pd.DataFrame
    most_participations: pd.DataFrame
    best_win_rate: pd.DataFrame
    best_attack: pd.DataFrame
    best_defense: pd.DataFrame
    biggest_attendances: pd.DataFrame
    biggest_routs: pd.DataFrame
    host_advantage: dict
    goals_trend: dict
    participants_vs_goals: dict
    most_improved: pd.DataFrame
    most_declined: pd.DataFrame
    narrative: dict[str, str] = field(default_factory=dict)


def top_champions(team_stats: pd.DataFrame, n: int = TOP_N) -> pd.DataFrame:
    """Top-N teams ranked by number of titles won."""
    cols = ["Team", "Titles", "RunnerUps", "ThirdPlaces", "Participations"]
    return (
        team_stats[team_stats["Titles"] > 0]
        .sort_values(["Titles", "RunnerUps"], ascending=False)[cols]
        .head(n)
        .reset_index(drop=True)
    )


def most_participations(team_stats: pd.DataFrame, n: int = TOP_N) -> pd.DataFrame:
    """Top-N teams ranked by number of World Cup appearances."""
    cols = ["Team", "Participations", "FirstAppearance", "LastAppearance", "Titles"]
    return (
        team_stats.sort_values("Participations", ascending=False)[cols]
        .head(n)
        .reset_index(drop=True)
    )


def best_win_rate(
    team_stats: pd.DataFrame, n: int = TOP_N, min_matches: int = MIN_MATCHES_FOR_WIN_RATE
) -> pd.DataFrame:
    """Top-N teams by "aproveitamento" (points won / points available), min matches filter."""
    cols = ["Team", "AproveitamentoPct", "WinRatePct", "MatchesPlayed", "Titles"]
    eligible = team_stats[team_stats["MatchesPlayed"] >= min_matches]
    return (
        eligible.sort_values("AproveitamentoPct", ascending=False)[cols]
        .head(n)
        .reset_index(drop=True)
    )


def best_attack(team_stats: pd.DataFrame, n: int = TOP_N, min_matches: int = MIN_MATCHES_FOR_WIN_RATE) -> pd.DataFrame:
    """Top-N teams by average goals scored per match."""
    cols = ["Team", "AvgGoalsForPerMatch", "GoalsFor", "MatchesPlayed"]
    eligible = team_stats[team_stats["MatchesPlayed"] >= min_matches]
    return (
        eligible.sort_values("AvgGoalsForPerMatch", ascending=False)[cols]
        .head(n)
        .reset_index(drop=True)
    )


def best_defense(team_stats: pd.DataFrame, n: int = TOP_N, min_matches: int = MIN_MATCHES_FOR_WIN_RATE) -> pd.DataFrame:
    """Top-N teams by fewest average goals conceded per match."""
    cols = ["Team", "AvgGoalsAgainstPerMatch", "GoalsAgainst", "MatchesPlayed"]
    eligible = team_stats[team_stats["MatchesPlayed"] >= min_matches]
    return (
        eligible.sort_values("AvgGoalsAgainstPerMatch", ascending=True)[cols]
        .head(n)
        .reset_index(drop=True)
    )


def biggest_attendances(matches: pd.DataFrame, n: int = TOP_N) -> pd.DataFrame:
    """Top-N single matches by stadium attendance."""
    cols = [
        "Year",
        "Stage",
        "Home Team Name",
        "Home Team Goals",
        "Away Team Goals",
        "Away Team Name",
        "Stadium",
        "Attendance",
    ]
    return matches.sort_values("Attendance", ascending=False)[cols].head(n).reset_index(drop=True)


def biggest_routs(matches: pd.DataFrame, n: int = TOP_N) -> pd.DataFrame:
    """Top-N most one-sided matches by absolute goal difference."""
    df = matches.copy()
    df["AbsGoalDifference"] = df["GoalDifference"].abs()
    cols = [
        "Year",
        "Stage",
        "Home Team Name",
        "Home Team Goals",
        "Away Team Goals",
        "Away Team Name",
        "AbsGoalDifference",
    ]
    return (
        df.sort_values("AbsGoalDifference", ascending=False)[cols]
        .head(n)
        .reset_index(drop=True)
    )


def host_advantage_analysis(team_cup_history: pd.DataFrame) -> dict:
    """Quantify whether hosting the tournament improves a team's performance.

    Compares host-nation team-cup rows against non-host rows on: title
    rate, average points-per-match ("PointsPct"), and average furthest
    stage reached.

    Args:
        team_cup_history: Output of
            :func:`src.features.team_cup_history.build_team_cup_history`.

    Returns:
        Dict with host vs. non-host title rate and average PointsPct, plus
        the number of hosts that won the title.
    """
    hosts = team_cup_history[team_cup_history["IsHost"]]
    non_hosts = team_cup_history[~team_cup_history["IsHost"]]

    host_titles = int((hosts["OfficialResult"] == "Champion").sum())
    host_podium = int(hosts["OfficialResult"].isin(["Champion", "Runner-up", "Third Place"]).sum())

    return {
        "n_host_editions": int(hosts["Year"].nunique()) if len(hosts) else 0,
        "n_unique_host_teams": int(hosts["Team"].nunique()) if len(hosts) else 0,
        "n_host_team_cup_rows": len(hosts),
        "host_titles": host_titles,
        "host_title_rate_pct": round(host_titles / len(hosts) * 100, 1) if len(hosts) else 0.0,
        "host_podium_rate_pct": round(host_podium / len(hosts) * 100, 1) if len(hosts) else 0.0,
        "host_avg_points_pct": round(hosts["PointsPct"].mean(), 2) if len(hosts) else 0.0,
        "non_host_avg_points_pct": round(non_hosts["PointsPct"].mean(), 2) if len(non_hosts) else 0.0,
        "host_avg_goals_for": round(hosts["AvgGoalsFor"].mean(), 2) if len(hosts) else 0.0,
        "non_host_avg_goals_for": round(non_hosts["AvgGoalsFor"].mean(), 2) if len(non_hosts) else 0.0,
    }


def goals_trend_analysis(cup_stats: pd.DataFrame) -> dict:
    """Fit a linear trend of average goals-per-match across editions.

    Args:
        cup_stats: Output of :func:`src.features.cup_stats.build_cup_stats`.

    Returns:
        Dict with the trend slope (goals/match per decade) and whether it
        is increasing or decreasing.
    """
    years = cup_stats["Year"].astype(float)
    goals_pm = cup_stats["AverageGoalsPerMatch"].astype(float)
    slope, intercept = np.polyfit(years, goals_pm, 1)
    direction = "increasing" if slope > 0.001 else "decreasing" if slope < -0.001 else "stable"
    return {
        "slope_per_year": round(float(slope), 5),
        "slope_per_decade": round(float(slope) * 10, 3),
        "direction": direction,
        "first_edition_avg_goals": round(float(goals_pm.iloc[0]), 2),
        "last_edition_avg_goals": round(float(goals_pm.iloc[-1]), 2),
        "overall_avg_goals": round(float(goals_pm.mean()), 2),
    }


def participants_vs_goals_correlation(cup_stats: pd.DataFrame) -> dict:
    """Correlate number of qualified teams with average goals per match.

    Args:
        cup_stats: Output of :func:`src.features.cup_stats.build_cup_stats`.

    Returns:
        Dict with the Pearson correlation coefficient and interpretation.
    """
    corr = cup_stats["QualifiedTeams"].corr(cup_stats["AverageGoalsPerMatch"])
    strength = (
        "weak" if abs(corr) < 0.3 else "moderate" if abs(corr) < 0.6 else "strong"
    )
    return {
        "correlation": round(float(corr), 3),
        "strength": strength,
        "direction": "positive" if corr > 0 else "negative",
    }


def generate_all_insights(
    team_stats: pd.DataFrame,
    team_cup_history: pd.DataFrame,
    cup_stats: pd.DataFrame,
    matches: pd.DataFrame,
    team_label_fn: Callable[[str], str] | None = None,
) -> InsightsBundle:
    """Compute every EDA insight and assemble a narrative summary.

    Args:
        team_stats: Output of :func:`src.features.team_stats.build_team_stats`.
        team_cup_history: Output of
            :func:`src.features.team_cup_history.build_team_cup_history`.
        cup_stats: Output of :func:`src.features.cup_stats.build_cup_stats`.
        matches: Cleaned match-level DataFrame.
        team_label_fn: Optional function mapping a canonical (English) team
            name to a display label (e.g. Portuguese translation) used only
            when composing the narrative sentences. Defaults to identity,
            so this module stays presentation-language-agnostic.

    Returns:
        Fully populated :class:`InsightsBundle`.
    """
    label = team_label_fn or (lambda name: name)
    evolution = compute_team_evolution(team_cup_history)

    champions = top_champions(team_stats)
    participations = most_participations(team_stats)
    win_rate = best_win_rate(team_stats)
    attack = best_attack(team_stats)
    defense = best_defense(team_stats)
    attendances = biggest_attendances(matches)
    routs = biggest_routs(matches)
    host_adv = host_advantage_analysis(team_cup_history)
    goals_trend = goals_trend_analysis(cup_stats)
    participants_corr = participants_vs_goals_correlation(cup_stats)
    most_improved = evolution.head(TOP_N).reset_index(drop=True)
    most_declined = evolution.tail(TOP_N).sort_values("TrendSlope").reset_index(drop=True)

    direction_pt = {"increasing": "aumentando", "decreasing": "diminuindo", "stable": "estável"}
    strength_pt = {"weak": "fraca", "moderate": "moderada", "strong": "forte"}
    dir_corr_pt = {"positive": "positiva", "negative": "negativa"}

    narrative = {
        "top_champion": (
            f"{label(champions.iloc[0]['Team'])} é o maior campeão da Copa do Mundo, com "
            f"{int(champions.iloc[0]['Titles'])} títulos."
        ),
        "most_participations": (
            f"{label(participations.iloc[0]['Team'])} é a seleção com mais participações em "
            f"Copas do Mundo ({int(participations.iloc[0]['Participations'])})."
        ),
        "best_win_rate": (
            f"{label(win_rate.iloc[0]['Team'])} tem o melhor aproveitamento histórico "
            f"({win_rate.iloc[0]['AproveitamentoPct']}% de pontos conquistados, mín. "
            f"{MIN_MATCHES_FOR_WIN_RATE} jogos)."
        ),
        "host_advantage": (
            f"Os países-sede venceram o título em {host_adv['host_title_rate_pct']}% das "
            f"edições que sediaram, com aproveitamento médio de {host_adv['host_avg_points_pct']}% "
            f"(sede) contra {host_adv['non_host_avg_points_pct']}% (visitante) -> "
            f"{'existe uma vantagem clara de jogar em casa' if host_adv['host_avg_points_pct'] > host_adv['non_host_avg_points_pct'] else 'não há uma vantagem forte de jogar em casa'}."
        ),
        "goals_trend": (
            f"A média de gols por jogo está {direction_pt[goals_trend['direction']]} ao longo do tempo "
            f"({goals_trend['first_edition_avg_goals']} na primeira edição contra "
            f"{goals_trend['last_edition_avg_goals']} na edição mais recente)."
        ),
        "participants_influence": (
            f"O número de seleções classificadas tem uma correlação {strength_pt[participants_corr['strength']]} "
            f"{dir_corr_pt[participants_corr['direction']]} "
            f"(r={participants_corr['correlation']}) com a média de gols por jogo."
        ),
        "most_improved": (
            f"{label(most_improved.iloc[0]['Team'])} apresenta a tendência de evolução mais "
            f"positiva ao longo da sua história em Copas do Mundo."
        ),
        "most_declined": (
            f"{label(most_declined.iloc[0]['Team'])} apresenta a queda de rendimento mais "
            f"acentuada ao longo da sua história em Copas do Mundo."
        ),
    }

    logger.info("Generated full insights bundle")
    return InsightsBundle(
        top_champions=champions,
        most_participations=participations,
        best_win_rate=win_rate,
        best_attack=attack,
        best_defense=defense,
        biggest_attendances=attendances,
        biggest_routs=routs,
        host_advantage=host_adv,
        goals_trend=goals_trend,
        participants_vs_goals=participants_corr,
        most_improved=most_improved,
        most_declined=most_declined,
        narrative=narrative,
    )
