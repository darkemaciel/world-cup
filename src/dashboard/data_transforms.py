"""Small page-facing data reshaping helpers (not chart drawing, not ETL)."""

from __future__ import annotations

import pandas as pd

from src.models.predict import FEATURE_LABELS_PT
from src.utils.i18n import translate_continent

RADAR_METRICS: dict[str, str] = {
    "Aproveitamento": "AproveitamentoPct",
    "Ataque": "AvgGoalsForPerMatch",
    "Defesa": "AvgGoalsAgainstPerMatch",
    "Títulos": "Titles",
    "Participações": "Participations",
    "Saldo de Gols": "GoalDifference",
}


def normalize_team_profile(team_row: pd.Series, all_teams: pd.DataFrame) -> dict[str, float]:
    """Scale one team's career stats to a shared 0-100 radar-axis profile.

    Args:
        team_row: A single row from ``team_stats`` (the team to profile).
        all_teams: The full ``team_stats`` DataFrame, used to derive each
            axis's scale (min/max across all teams).

    Returns:
        Dict of axis label -> value in ``[0, 100]``.
    """
    max_titles = all_teams["Titles"].max() or 1
    max_participations = all_teams["Participations"].max() or 1
    max_attack = all_teams["AvgGoalsForPerMatch"].max() or 1
    min_defense = all_teams["AvgGoalsAgainstPerMatch"].min()
    max_defense = all_teams["AvgGoalsAgainstPerMatch"].max()
    defense_range = (max_defense - min_defense) or 1
    max_gd = all_teams["GoalDifference"].abs().max() or 1

    return {
        "Aproveitamento": round(float(team_row["AproveitamentoPct"]), 1),
        "Ataque": round(float(team_row["AvgGoalsForPerMatch"] / max_attack * 100), 1),
        "Defesa": round(
            float((1 - (team_row["AvgGoalsAgainstPerMatch"] - min_defense) / defense_range) * 100), 1
        ),
        "Títulos": round(float(team_row["Titles"] / max_titles * 100), 1),
        "Participações": round(float(team_row["Participations"] / max_participations * 100), 1),
        "Saldo de Gols": round(float((team_row["GoalDifference"] + max_gd) / (2 * max_gd) * 100), 1),
    }


def humanize_feature_name(raw_name: str) -> str:
    """Translate a (possibly one-hot-encoded) model feature name to Portuguese.

    Args:
        raw_name: Feature name as it appears post-``ColumnTransformer``
            (e.g. ``"num__TitlesBefore"`` or ``"cat__Continent_Europe"``).

    Returns:
        A human-readable Portuguese label.
    """
    if raw_name.startswith("cat__Continent_"):
        continent = raw_name.replace("cat__Continent_", "")
        return f"Confederação: {translate_continent(continent)}"
    name = raw_name.replace("num__", "")
    return FEATURE_LABELS_PT.get(name, name)


def bucket_decade(years: pd.Series) -> pd.Series:
    """Bucket a Series of years into decades (e.g. 1994 -> 1990)."""
    return (years // 10 * 10).astype(int)


def build_comparison_table(
    team_a_row: pd.Series,
    team_b_row: pd.Series,
    team_a_name: str,
    team_b_name: str,
    metrics: list[tuple[str, str]],
) -> pd.DataFrame:
    """Build a long side-by-side comparison table for two teams.

    Args:
        team_a_row: Row from ``team_stats`` for the first team.
        team_b_row: Row from ``team_stats`` for the second team.
        team_a_name: Display name for the first team (used as a column header).
        team_b_name: Display name for the second team (used as a column header).
        metrics: List of ``(column_name, pretty_label)`` pairs to include.

    Returns:
        DataFrame with columns ``["Métrica", team_a_name, team_b_name, "Diferença"]``.
    """
    rows = []
    for col, label in metrics:
        value_a = team_a_row[col]
        value_b = team_b_row[col]
        rows.append(
            {
                "Métrica": label,
                team_a_name: value_a,
                team_b_name: value_b,
                "Diferença": round(float(value_a) - float(value_b), 2),
            }
        )
    return pd.DataFrame(rows)
