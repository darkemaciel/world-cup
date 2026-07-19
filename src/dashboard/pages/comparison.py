"""Página Comparação: compare duas seleções lado a lado."""

from __future__ import annotations

import dash
import dash_bootstrap_components as dbc
import pandas as pd
from dash import Input, Output, State, callback, dash_table, dcc, html

from src.dashboard import ids
from src.dashboard.components.export_button import csv_export_group
from src.dashboard.components.filter_bar import team_dropdown
from src.dashboard.components.graph_config import styled_graph
from src.dashboard.data_loader import load_team_cup_history, load_team_stats
from src.dashboard.data_transforms import build_comparison_table, normalize_team_profile
from src.visualization import bar_chart, empty_state_figure, radar_chart
from src.visualization.charts import line_chart

dash.register_page(__name__, path="/comparacao", name="Comparação", order=4)

_COMPARISON_METRICS: list[tuple[str, str]] = [
    ("Participations", "Participações"),
    ("Titles", "Títulos"),
    ("RunnerUps", "Vice-campeonatos"),
    ("MatchesPlayed", "Jogos Disputados"),
    ("Wins", "Vitórias"),
    ("Draws", "Empates"),
    ("Losses", "Derrotas"),
    ("GoalsFor", "Gols Marcados"),
    ("GoalsAgainst", "Gols Sofridos"),
    ("GoalDifference", "Saldo de Gols"),
    ("WinRatePct", "Taxa de Vitórias (%)"),
    ("AproveitamentoPct", "Aproveitamento (%)"),
]


def layout() -> html.Div:
    """Build the Comparação page layout."""
    team_stats = load_team_stats()
    teams_sorted = team_stats.sort_values("Titles", ascending=False)["Team"]
    default_a = teams_sorted.iloc[0] if len(teams_sorted) > 0 else None
    default_b = teams_sorted.iloc[1] if len(teams_sorted) > 1 else None
    return html.Div(
        [
            html.Div("Comparação de Seleções", className="page-title"),
            html.Div("Compare o histórico de duas seleções lado a lado.", className="page-subtitle"),
            dbc.Row(
                [
                    dbc.Col(team_dropdown(ids.COMPARE_TEAM_A, team_stats, default=default_a), md=5),
                    dbc.Col(html.Div("vs", className="text-center fw-bold pt-2"), md=2),
                    dbc.Col(team_dropdown(ids.COMPARE_TEAM_B, team_stats, default=default_b), md=5),
                ],
                className="filter-row align-items-center",
            ),
            html.Div(id=ids.COMPARE_WARNING_ALERT),
            dbc.Row(
                [
                    dbc.Col(
                        html.Div(styled_graph(ids.COMPARE_RADAR, empty_state_figure()), className="chart-card"), md=5
                    ),
                    dbc.Col(
                        html.Div(styled_graph(ids.COMPARE_BAR, empty_state_figure()), className="chart-card"), md=7
                    ),
                ]
            ),
            html.Div(styled_graph(ids.COMPARE_EVOLUTION_LINE, empty_state_figure()), className="chart-card"),
            html.Div(
                [
                    html.Div("Tabela Comparativa", className="section-title"),
                    csv_export_group(ids.COMPARE_EXPORT, "Exportar comparação (CSV)"),
                    dash_table.DataTable(
                        id=ids.COMPARE_TABLE,
                        page_size=15,
                        style_as_list_view=True,
                        style_header={"backgroundColor": "#262624", "color": "#ffffff", "fontWeight": "600"},
                        style_cell={"backgroundColor": "#1a1a19", "color": "#c3c2b7", "border": "1px solid #2c2c2a"},
                    ),
                    dcc.Store(id=ids.COMPARE_DATA_STORE),
                ],
                className="chart-card",
            ),
        ]
    )


@callback(
    Output(ids.COMPARE_WARNING_ALERT, "children"),
    Output(ids.COMPARE_RADAR, "figure"),
    Output(ids.COMPARE_BAR, "figure"),
    Output(ids.COMPARE_EVOLUTION_LINE, "figure"),
    Output(ids.COMPARE_TABLE, "data"),
    Output(ids.COMPARE_TABLE, "columns"),
    Output(ids.COMPARE_DATA_STORE, "data"),
    Input(ids.COMPARE_TEAM_A, "value"),
    Input(ids.COMPARE_TEAM_B, "value"),
)
def _update_comparison(team_a: str | None, team_b: str | None):
    empty = empty_state_figure()
    if not team_a or not team_b:
        return None, empty, empty, empty, [], [], None
    if team_a == team_b:
        alert = dbc.Alert("Selecione duas seleções diferentes para comparar.", color="warning", className="mb-3")
        return alert, empty, empty, empty, [], [], None

    team_stats = load_team_stats()
    row_a = team_stats[team_stats["Team"] == team_a].iloc[0]
    row_b = team_stats[team_stats["Team"] == team_b].iloc[0]

    profile_a = normalize_team_profile(row_a, team_stats)
    profile_b = normalize_team_profile(row_b, team_stats)
    radar_fig = radar_chart(
        list(profile_a.keys()),
        {row_a["TeamDisplay"]: list(profile_a.values()), row_b["TeamDisplay"]: list(profile_b.values())},
        title="Perfil Comparativo",
    )

    bar_source = build_comparison_table(
        row_a, row_b, row_a["TeamDisplay"], row_b["TeamDisplay"],
        [("Titles", "Títulos"), ("Wins", "Vitórias"), ("Draws", "Empates"), ("Losses", "Derrotas")],
    )
    bar_long = bar_source.melt(id_vars="Métrica", value_vars=[row_a["TeamDisplay"], row_b["TeamDisplay"]], var_name="Seleção", value_name="Valor")
    bar_fig = bar_chart(bar_long, x="Métrica", y="Valor", color="Seleção", barmode="group", title="Comparação de Totais Históricos")

    history = load_team_cup_history()
    hist_a = history[history["Team"] == team_a][["Year", "PointsPct"]].assign(Seleção=row_a["TeamDisplay"])
    hist_b = history[history["Team"] == team_b][["Year", "PointsPct"]].assign(Seleção=row_b["TeamDisplay"])
    evolution_fig = line_chart(
        pd.concat([hist_a, hist_b], ignore_index=True),
        x="Year",
        y="PointsPct",
        color="Seleção",
        title="Evolução do Desempenho por Copa",
        labels={"Year": "Ano", "PointsPct": "Aproveitamento (%)"},
    )

    table_df = build_comparison_table(row_a, row_b, row_a["TeamDisplay"], row_b["TeamDisplay"], _COMPARISON_METRICS)
    columns = [{"name": c, "id": c} for c in table_df.columns]

    return None, radar_fig, bar_fig, evolution_fig, table_df.to_dict("records"), columns, table_df.to_dict("records")


@callback(
    Output(f"{ids.COMPARE_EXPORT}-download", "data"),
    Input(f"{ids.COMPARE_EXPORT}-btn", "n_clicks"),
    State(ids.COMPARE_DATA_STORE, "data"),
    prevent_initial_call=True,
)
def _export_comparison(n_clicks, stored_data):
    if not n_clicks or not stored_data:
        return dash.no_update
    df = pd.DataFrame(stored_data)
    return dcc.send_data_frame(df.to_csv, "comparacao_selecoes.csv", index=False)
