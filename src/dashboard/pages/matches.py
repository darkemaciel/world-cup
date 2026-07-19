"""Página Jogos: distribuição de gols, heatmap, placares e resultados."""

from __future__ import annotations

import dash
import dash_bootstrap_components as dbc
import pandas as pd
from dash import Input, Output, State, callback, dash_table, dcc, html

from src.dashboard import ids
from src.dashboard.components.export_button import csv_export_group
from src.dashboard.components.filter_bar import stage_dropdown, team_dropdown, year_range_slider
from src.dashboard.components.graph_config import styled_graph
from src.dashboard.data_loader import load_cup_stats, load_matches, load_team_stats
from src.dashboard.data_transforms import bucket_decade
from src.processing.clean_matches import STAGE_ORDER
from src.utils.i18n import translate_stage
from src.visualization import bar_chart, empty_state_figure, heatmap_chart, histogram_chart

dash.register_page(__name__, path="/jogos", name="Jogos", order=3)


def layout() -> html.Div:
    """Build the Jogos page layout."""
    cup_stats = load_cup_stats()
    team_stats = load_team_stats()
    return html.Div(
        [
            html.Div("Jogos", className="page-title"),
            html.Div("Explore os 836 jogos disputados em todas as Copas do Mundo.", className="page-subtitle"),
            dbc.Row(
                [
                    dbc.Col(year_range_slider(ids.MATCHES_YEAR_SLIDER, cup_stats), md=5),
                    dbc.Col(stage_dropdown(ids.MATCHES_STAGE_DROPDOWN), md=4),
                    dbc.Col(team_dropdown(ids.MATCHES_TEAM_DROPDOWN, team_stats, placeholder="Todas as seleções"), md=3),
                ],
                className="filter-row",
            ),
            html.Div(id=ids.MATCHES_RESULTS_COUNT_TEXT, className="page-subtitle"),
            dbc.Row(
                [
                    dbc.Col(
                        html.Div(styled_graph(ids.MATCHES_GOALS_HIST, empty_state_figure()), className="chart-card"),
                        md=6,
                    ),
                    dbc.Col(
                        html.Div(styled_graph(ids.MATCHES_HEATMAP, empty_state_figure()), className="chart-card"),
                        md=6,
                    ),
                ]
            ),
            dbc.Row(
                [
                    dbc.Col(
                        html.Div(
                            styled_graph(ids.MATCHES_SCORELINES_BAR, empty_state_figure()), className="chart-card"
                        ),
                        md=6,
                    ),
                    dbc.Col(
                        html.Div(styled_graph(ids.MATCHES_RESULTS_BAR, empty_state_figure()), className="chart-card"),
                        md=6,
                    ),
                ]
            ),
            html.Div(
                [
                    html.Div("Partidas Filtradas", className="section-title"),
                    csv_export_group(ids.MATCHES_EXPORT, "Exportar jogos (CSV)"),
                    dash_table.DataTable(
                        id=ids.MATCHES_TABLE,
                        page_size=12,
                        style_as_list_view=True,
                        style_header={"backgroundColor": "#262624", "color": "#ffffff", "fontWeight": "600"},
                        style_cell={"backgroundColor": "#1a1a19", "color": "#c3c2b7", "border": "1px solid #2c2c2a"},
                        sort_action="native",
                    ),
                ],
                className="chart-card",
            ),
        ]
    )


def _filter_matches(year_range: list[int], stages: list[str] | None, team: str | None) -> pd.DataFrame:
    matches = load_matches()
    start, end = year_range
    filtered = matches[(matches["Year"] >= start) & (matches["Year"] <= end)]
    if stages:
        filtered = filtered[filtered["Stage"].astype(str).isin(stages)]
    if team:
        filtered = filtered[(filtered["Home Team Name"] == team) | (filtered["Away Team Name"] == team)]
    return filtered


@callback(
    Output(ids.MATCHES_GOALS_HIST, "figure"),
    Output(ids.MATCHES_HEATMAP, "figure"),
    Output(ids.MATCHES_SCORELINES_BAR, "figure"),
    Output(ids.MATCHES_RESULTS_BAR, "figure"),
    Output(ids.MATCHES_RESULTS_COUNT_TEXT, "children"),
    Output(ids.MATCHES_TABLE, "data"),
    Output(ids.MATCHES_TABLE, "columns"),
    Input(ids.MATCHES_YEAR_SLIDER, "value"),
    Input(ids.MATCHES_STAGE_DROPDOWN, "value"),
    Input(ids.MATCHES_TEAM_DROPDOWN, "value"),
)
def _update_matches(year_range, stages, team):
    if not year_range:
        empty = empty_state_figure()
        return empty, empty, empty, empty, "", [], []

    filtered = _filter_matches(year_range, stages, team)
    if filtered.empty:
        empty = empty_state_figure()
        return empty, empty, empty, empty, "Nenhum jogo encontrado para os filtros selecionados.", [], []

    goals_fig = histogram_chart(
        filtered, x="TotalGoals", title="Distribuição de Gols por Partida", labels={"TotalGoals": "Total de Gols"}
    )

    heat_source = filtered.copy()
    heat_source["Decada"] = bucket_decade(heat_source["Year"])
    pivot = heat_source.pivot_table(
        index="StageDisplay", columns="Decada", values="TotalGoals", aggfunc="mean"
    ).round(2)
    stage_row_order = [translate_stage(s) for s in STAGE_ORDER if translate_stage(s) in pivot.index]
    pivot = pivot.reindex(stage_row_order)
    heatmap_fig = (
        heatmap_chart(pivot, title="Média de Gols por Fase e Década", zlabel="Média de Gols")
        if not pivot.empty
        else empty_state_figure()
    )

    scorelines = filtered.copy()
    scorelines["Placar"] = (
        scorelines[["Home Team Goals", "Away Team Goals"]].max(axis=1).astype(str)
        + " x "
        + scorelines[["Home Team Goals", "Away Team Goals"]].min(axis=1).astype(str)
    )
    scoreline_counts = scorelines["Placar"].value_counts().reset_index()
    scoreline_counts.columns = ["Placar", "Ocorrencias"]
    scorelines_fig = bar_chart(
        scoreline_counts,
        x="Placar",
        y="Ocorrencias",
        sort_desc=True,
        top_n=10,
        title="Placares Mais Comuns",
        labels={"Placar": "Placar", "Ocorrencias": "Nº de Jogos"},
    )

    results_counts = filtered["ResultDisplay"].value_counts().reset_index()
    results_counts.columns = ["Resultado", "Quantidade"]
    results_fig = bar_chart(
        results_counts,
        x="Resultado",
        y="Quantidade",
        title="Distribuição de Resultados",
        labels={"Resultado": "Resultado", "Quantidade": "Nº de Jogos"},
    )

    count_text = f"{len(filtered)} jogos encontrados para os filtros selecionados."

    table_cols = ["Year", "StageDisplay", "HomeTeamDisplay", "Home Team Goals", "Away Team Goals", "AwayTeamDisplay", "Stadium", "Attendance"]
    table_labels = {
        "Year": "Ano",
        "StageDisplay": "Fase",
        "HomeTeamDisplay": "Mandante",
        "Home Team Goals": "Gols M.",
        "Away Team Goals": "Gols V.",
        "AwayTeamDisplay": "Visitante",
        "Stadium": "Estádio",
        "Attendance": "Público",
    }
    table_df = filtered[table_cols].rename(columns=table_labels).sort_values("Ano")
    columns = [{"name": c, "id": c} for c in table_df.columns]

    return goals_fig, heatmap_fig, scorelines_fig, results_fig, count_text, table_df.to_dict("records"), columns


@callback(
    Output(f"{ids.MATCHES_EXPORT}-download", "data"),
    Input(f"{ids.MATCHES_EXPORT}-btn", "n_clicks"),
    State(ids.MATCHES_YEAR_SLIDER, "value"),
    State(ids.MATCHES_STAGE_DROPDOWN, "value"),
    State(ids.MATCHES_TEAM_DROPDOWN, "value"),
    prevent_initial_call=True,
)
def _export_matches(n_clicks, year_range, stages, team):
    if not n_clicks:
        return dash.no_update
    filtered = _filter_matches(year_range, stages, team)
    return dcc.send_data_frame(filtered.to_csv, "jogos_filtrados.csv", index=False)
