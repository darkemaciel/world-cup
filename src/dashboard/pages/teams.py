"""Página Seleções: perfil detalhado de uma seleção (filtro por time)."""

from __future__ import annotations

import dash
import dash_bootstrap_components as dbc
from dash import Input, Output, State, callback, dash_table, dcc, html

from src.dashboard import ids
from src.dashboard.components.export_button import csv_export_group
from src.dashboard.components.filter_bar import team_dropdown
from src.dashboard.components.graph_config import styled_graph
from src.dashboard.components.kpi_card import kpi_card
from src.dashboard.data_loader import load_team_cup_history, load_team_stats
from src.dashboard.data_transforms import normalize_team_profile
from src.visualization import bar_chart, empty_state_figure, radar_chart
from src.visualization.charts import line_chart

dash.register_page(__name__, path="/selecoes", name="Seleções", order=2)

_DEFAULT_TEAM = "Brazil"


def layout() -> html.Div:
    """Build the Seleções page layout."""
    team_stats = load_team_stats()
    default = _DEFAULT_TEAM if _DEFAULT_TEAM in team_stats["Team"].values else team_stats["Team"].iloc[0]
    return html.Div(
        [
            html.Div("Seleções", className="page-title"),
            html.Div("Perfil histórico detalhado de cada seleção.", className="page-subtitle"),
            dbc.Row(
                dbc.Col(team_dropdown(ids.TEAMS_DROPDOWN, team_stats, default=default), md=5),
                className="filter-row",
            ),
            html.Div(id=ids.TEAMS_STAT_CARDS),
            dbc.Row(
                [
                    dbc.Col(
                        html.Div(styled_graph(ids.TEAMS_RADAR, empty_state_figure()), className="chart-card"), md=5
                    ),
                    dbc.Col(
                        html.Div(
                            styled_graph(ids.TEAMS_EVOLUTION_LINE, empty_state_figure()), className="chart-card"
                        ),
                        md=7,
                    ),
                ]
            ),
            html.Div(styled_graph(ids.TEAMS_GOALS_BAR, empty_state_figure()), className="chart-card"),
            html.Div(
                [
                    html.Div("Histórico por Copa", className="section-title"),
                    csv_export_group(ids.TEAMS_EXPORT, "Exportar histórico (CSV)"),
                    dash_table.DataTable(
                        id=ids.TEAMS_HISTORY_TABLE,
                        page_size=10,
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


@callback(
    Output(ids.TEAMS_STAT_CARDS, "children"),
    Output(ids.TEAMS_RADAR, "figure"),
    Output(ids.TEAMS_EVOLUTION_LINE, "figure"),
    Output(ids.TEAMS_GOALS_BAR, "figure"),
    Output(ids.TEAMS_HISTORY_TABLE, "data"),
    Output(ids.TEAMS_HISTORY_TABLE, "columns"),
    Input(ids.TEAMS_DROPDOWN, "value"),
)
def _update_team_profile(team: str | None):
    team_stats = load_team_stats()
    if not team or team not in team_stats["Team"].values:
        empty = empty_state_figure()
        return html.Div(), empty, empty, empty, [], []

    row = team_stats[team_stats["Team"] == team].iloc[0]
    history = load_team_cup_history()
    team_history = history[history["Team"] == team].sort_values("Year")

    cards = dbc.Row(
        [
            dbc.Col(kpi_card("Participações", str(int(row["Participations"])), icon="bi-calendar-check", color="primary"), md=2),
            dbc.Col(kpi_card("Títulos", str(int(row["Titles"])), icon="bi-trophy-fill", color="warning"), md=2),
            dbc.Col(kpi_card("Vice-campeonatos", str(int(row["RunnerUps"])), icon="bi-award", color="secondary"), md=2),
            dbc.Col(kpi_card("Aproveitamento", f"{row['AproveitamentoPct']}%", icon="bi-graph-up-arrow", color="success"), md=2),
            dbc.Col(kpi_card("Jogos", str(int(row["MatchesPlayed"])), icon="bi-dribbble", color="info"), md=2),
            dbc.Col(kpi_card("Saldo de Gols", str(int(row["GoalDifference"])), icon="bi-bullseye", color="danger"), md=2),
        ],
        className="mb-3",
    )

    profile = normalize_team_profile(row, team_stats)
    radar_fig = radar_chart(
        list(profile.keys()), {row["TeamDisplay"]: list(profile.values())}, title=f"Perfil de {row['TeamDisplay']}"
    )

    evolution_fig = line_chart(
        team_history,
        x="Year",
        y="PointsPct",
        title="Desempenho por Copa (% de pontos conquistados)",
        labels={"Year": "Ano", "PointsPct": "Aproveitamento (%)"},
    )

    goals_fig = bar_chart(
        team_history,
        x="Year",
        y="GoalsFor",
        title="Gols Marcados por Edição",
        labels={"Year": "Ano", "GoalsFor": "Gols Marcados"},
    )
    goals_against_trace = bar_chart(
        team_history, x="Year", y="GoalsAgainst", labels={"Year": "Ano", "GoalsAgainst": "Gols Sofridos"}
    )
    for trace in goals_against_trace.data:
        trace.name = "Gols Sofridos"
        trace.marker.color = "#e66767"
        goals_fig.add_trace(trace)
    goals_fig.data[0].name = "Gols Marcados"
    goals_fig.update_layout(barmode="group", showlegend=True)

    table_cols = ["Year", "FurthestStageDisplay", "OfficialResultDisplay", "MatchesPlayed", "Wins", "Draws", "Losses", "GoalsFor", "GoalsAgainst"]
    table_labels = {
        "Year": "Ano",
        "FurthestStageDisplay": "Fase Alcançada",
        "OfficialResultDisplay": "Resultado",
        "MatchesPlayed": "Jogos",
        "Wins": "Vitórias",
        "Draws": "Empates",
        "Losses": "Derrotas",
        "GoalsFor": "Gols Pró",
        "GoalsAgainst": "Gols Contra",
    }
    table_df = team_history[table_cols].rename(columns=table_labels)
    columns = [{"name": c, "id": c} for c in table_df.columns]

    return cards, radar_fig, evolution_fig, goals_fig, table_df.to_dict("records"), columns


@callback(
    Output(f"{ids.TEAMS_EXPORT}-download", "data"),
    Input(f"{ids.TEAMS_EXPORT}-btn", "n_clicks"),
    State(ids.TEAMS_DROPDOWN, "value"),
    prevent_initial_call=True,
)
def _export_team_history(n_clicks: int | None, team: str | None):
    if not n_clicks or not team:
        return dash.no_update
    history = load_team_cup_history()
    team_history = history[history["Team"] == team]
    return dcc.send_data_frame(team_history.to_csv, f"historico_{team}.csv", index=False)
