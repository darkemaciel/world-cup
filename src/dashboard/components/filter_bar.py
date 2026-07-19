"""Reusable filter-control factories shared across dashboard pages."""

from __future__ import annotations

import pandas as pd
from dash import dcc

from src.processing.clean_matches import STAGE_ORDER
from src.utils.i18n import translate_stage


def year_range_slider(id_: str, cup_stats: pd.DataFrame, *, step: int = 4) -> dcc.RangeSlider:
    """Build a year-range slider spanning every recorded World Cup edition.

    Args:
        id_: Component id.
        cup_stats: Tournament-level DataFrame (used to derive min/max year
            and the tick marks).
        step: Unused placeholder for a fixed step; editions are irregular
            (4-yearly with WWII gaps) so marks are built from actual years.

    Returns:
        A configured ``dcc.RangeSlider``.
    """
    years = sorted(cup_stats["Year"].unique())
    marks = {int(y): str(y) for y in years[::2]}
    return dcc.RangeSlider(
        id=id_,
        min=years[0],
        max=years[-1],
        value=[years[0], years[-1]],
        marks=marks,
        step=None,
        allowCross=False,
        tooltip={"placement": "bottom", "always_visible": False},
    )


def stage_dropdown(id_: str, *, multi: bool = True) -> dcc.Dropdown:
    """Build a match-stage filter dropdown, options translated to Portuguese."""
    options = [{"label": translate_stage(s), "value": s} for s in STAGE_ORDER]
    return dcc.Dropdown(
        id=id_,
        options=options,
        multi=multi,
        placeholder="Todas as fases",
        className="dashboard-dropdown",
    )


def team_dropdown(
    id_: str,
    team_stats: pd.DataFrame,
    *,
    multi: bool = False,
    default: str | None = None,
    placeholder: str = "Selecione uma seleção",
) -> dcc.Dropdown:
    """Build a team filter dropdown, sorted alphabetically by display name."""
    options_df = team_stats[["Team", "TeamDisplay"]].sort_values("TeamDisplay")
    options = [{"label": row.TeamDisplay, "value": row.Team} for row in options_df.itertuples()]
    return dcc.Dropdown(
        id=id_,
        options=options,
        multi=multi,
        value=default,
        placeholder=placeholder,
        className="dashboard-dropdown",
    )


def continent_dropdown(id_: str, *, multi: bool = True) -> dcc.Dropdown:
    """Build a continent filter dropdown."""
    from src.utils.i18n import CONTINENT_PT

    options = [{"label": pt, "value": en} for en, pt in CONTINENT_PT.items() if en != "Unknown"]
    return dcc.Dropdown(
        id=id_,
        options=options,
        multi=multi,
        placeholder="Todos os continentes",
        className="dashboard-dropdown",
    )
