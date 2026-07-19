"""Página História: evolução dos campeões, títulos, participações e gols."""

from __future__ import annotations

import dash
import dash_bootstrap_components as dbc
from dash import Input, Output, callback, html

from src.dashboard import ids
from src.dashboard.components.filter_bar import year_range_slider
from src.dashboard.components.graph_config import styled_graph
from src.dashboard.data_loader import load_cup_stats, load_team_cup_history
from src.visualization import bar_chart, empty_state_figure, scatter_bubble_chart, sunburst_chart
from src.visualization.charts import line_chart

dash.register_page(__name__, path="/historia", name="História", order=1)


def layout() -> html.Div:
    """Build the História page layout."""
    cup_stats = load_cup_stats()
    return html.Div(
        [
            html.Div("História da Copa do Mundo", className="page-title"),
            html.Div(
                "Evolução dos campeões, títulos, participações e gols ao longo das edições.",
                className="page-subtitle",
            ),
            dbc.Row(
                dbc.Col(year_range_slider(ids.HISTORY_DECADE_SLIDER, cup_stats), md=8),
                className="filter-row",
            ),
            dbc.Row(
                [
                    dbc.Col(
                        html.Div(styled_graph(ids.HISTORY_CHAMPIONS_LINE, empty_state_figure()), className="chart-card"),
                        md=12,
                    ),
                ]
            ),
            dbc.Row(
                [
                    dbc.Col(
                        html.Div(styled_graph(ids.HISTORY_TITLES_BAR, empty_state_figure()), className="chart-card"),
                        md=6,
                    ),
                    dbc.Col(
                        html.Div(
                            styled_graph(ids.HISTORY_PARTICIPATIONS_BAR, empty_state_figure()), className="chart-card"
                        ),
                        md=6,
                    ),
                ]
            ),
            dbc.Row(
                [
                    dbc.Col(
                        html.Div(styled_graph(ids.HISTORY_GOALS_LINE, empty_state_figure()), className="chart-card"),
                        md=6,
                    ),
                    dbc.Col(
                        html.Div(styled_graph(ids.HISTORY_SUNBURST, empty_state_figure()), className="chart-card"),
                        md=6,
                    ),
                ]
            ),
        ]
    )


@callback(
    Output(ids.HISTORY_CHAMPIONS_LINE, "figure"),
    Output(ids.HISTORY_TITLES_BAR, "figure"),
    Output(ids.HISTORY_PARTICIPATIONS_BAR, "figure"),
    Output(ids.HISTORY_GOALS_LINE, "figure"),
    Output(ids.HISTORY_SUNBURST, "figure"),
    Input(ids.HISTORY_DECADE_SLIDER, "value"),
)
def _update_history(year_range: list[int]):
    if not year_range:
        empty = empty_state_figure()
        return empty, empty, empty, empty, empty

    start, end = year_range
    history = load_team_cup_history()
    cup_stats = load_cup_stats()

    history_f = history[(history["Year"] >= start) & (history["Year"] <= end)]
    cup_stats_f = cup_stats[(cup_stats["Year"] >= start) & (cup_stats["Year"] <= end)]

    champions = history_f[history_f["OfficialResult"] == "Champion"].sort_values("Year")
    champions_fig = scatter_bubble_chart(
        champions,
        x="Year",
        y="TeamDisplay",
        color="ContinentDisplay",
        text="TeamDisplay",
        title="Linha do Tempo dos Campeões",
        labels={"Year": "Ano", "TeamDisplay": "Campeão", "ContinentDisplay": "Continente"},
        height=420,
    )
    champions_fig.update_traces(marker=dict(size=16))

    titles_by_team = (
        history_f[history_f["OfficialResult"] == "Champion"]
        .groupby("TeamDisplay", as_index=False)
        .size()
        .rename(columns={"size": "Titulos"})
    )
    titles_fig = (
        bar_chart(
            titles_by_team,
            x="TeamDisplay",
            y="Titulos",
            sort_desc=True,
            top_n=15,
            title="Títulos por Seleção",
            labels={"TeamDisplay": "Seleção", "Titulos": "Títulos"},
        )
        if len(titles_by_team)
        else empty_state_figure()
    )

    participations_by_team = history_f.groupby("TeamDisplay", as_index=False).agg(
        Participacoes=("Year", "nunique")
    )
    participations_fig = bar_chart(
        participations_by_team,
        x="Participacoes",
        y="TeamDisplay",
        orientation="h",
        sort_desc=True,
        top_n=15,
        title="Participações por Seleção",
        labels={"TeamDisplay": "Seleção", "Participacoes": "Participações"},
    )

    goals_fig = line_chart(
        cup_stats_f,
        x="Year",
        y="AverageGoalsPerMatch",
        title="Evolução da Média de Gols por Partida",
        labels={"Year": "Ano", "AverageGoalsPerMatch": "Média de Gols/Partida"},
    )

    sunburst_source = (
        history_f[history_f["OfficialResult"] == "Champion"]
        .groupby(["ContinentDisplay", "TeamDisplay"], as_index=False)
        .size()
        .rename(columns={"size": "Titulos"})
    )
    sunburst_fig = (
        sunburst_chart(
            sunburst_source,
            path=["ContinentDisplay", "TeamDisplay"],
            values="Titulos",
            title="Distribuição de Títulos por Continente",
        )
        if len(sunburst_source)
        else empty_state_figure()
    )

    return champions_fig, titles_fig, participations_fig, goals_fig, sunburst_fig
