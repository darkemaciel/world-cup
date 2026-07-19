"""Página Insights: descobertas automáticas geradas a partir dos dados."""

from __future__ import annotations

import dash
import dash_bootstrap_components as dbc
from dash import dash_table, html

from src.dashboard.components.graph_config import styled_graph
from src.dashboard.data_loader import load_insights, load_team_evolution
from src.utils.i18n import translate_stage, translate_team
from src.visualization import bar_chart, sankey_chart

dash.register_page(__name__, path="/insights", name="Insights", order=5)

_TABLE_STYLE = dict(
    style_as_list_view=True,
    style_header={"backgroundColor": "#262624", "color": "#ffffff", "fontWeight": "600"},
    style_cell={"backgroundColor": "#1a1a19", "color": "#c3c2b7", "border": "1px solid #2c2c2a"},
)


def _narrative_cards(narrative: dict[str, str]) -> dbc.Row:
    icons = {
        "top_champion": "bi-trophy-fill",
        "most_participations": "bi-calendar-check",
        "best_win_rate": "bi-graph-up-arrow",
        "host_advantage": "bi-house-heart-fill",
        "goals_trend": "bi-bullseye",
        "participants_influence": "bi-people-fill",
        "most_improved": "bi-arrow-up-circle-fill",
        "most_declined": "bi-arrow-down-circle-fill",
    }
    cards = [
        dbc.Col(
            dbc.Alert(
                [html.I(className=f"bi {icons.get(key, 'bi-info-circle')} me-2"), text],
                className="narrative-alert mb-3",
            ),
            md=6,
        )
        for key, text in narrative.items()
    ]
    return dbc.Row(cards)


def _sankey_host_champion(host_advantage: dict) -> html.Div:
    labels = ["Sede: Vence", "Sede: Não Vence", "Título Sede", "Título Visitante"]
    host_titles = host_advantage.get("host_titles", 0)
    host_editions = host_advantage.get("n_host_editions", 1) or 1
    host_no_title = max(host_editions - host_titles, 0)
    source = [0, 1]
    target = [2, 3]
    value = [host_titles, host_no_title]
    fig = sankey_chart(
        labels,
        source,
        target,
        value,
        title="Fluxo: País-Sede x Conquista do Título",
        height=320,
    )
    return html.Div(styled_graph("insights-sankey", fig), className="chart-card")


def layout() -> html.Div:
    """Build the Insights page layout."""
    bundle = load_insights()
    evolution = load_team_evolution()

    best_attack = bundle.best_attack.assign(Team=lambda d: d["Team"].map(translate_team))
    best_defense = bundle.best_defense.assign(Team=lambda d: d["Team"].map(translate_team))
    top_champions = bundle.top_champions.assign(Team=lambda d: d["Team"].map(translate_team))

    attack_fig = bar_chart(
        best_attack, x="Team", y="AvgGoalsForPerMatch", sort_desc=True, title="Melhores Ataques (média de gols/jogo)",
        labels={"Team": "Seleção", "AvgGoalsForPerMatch": "Média de Gols"},
    )
    defense_fig = bar_chart(
        best_defense, x="Team", y="AvgGoalsAgainstPerMatch", title="Melhores Defesas (média de gols sofridos/jogo)",
        labels={"Team": "Seleção", "AvgGoalsAgainstPerMatch": "Média de Gols Sofridos"},
    )
    champions_fig = bar_chart(
        top_champions, x="Team", y="Titles", sort_desc=True, title="Maiores Campeões",
        labels={"Team": "Seleção", "Titles": "Títulos"},
    )
    improved_fig = bar_chart(
        evolution.head(10), x="TeamDisplay", y="TrendSlope", sort_desc=True, title="Seleções que Mais Evoluíram",
        labels={"TeamDisplay": "Seleção", "TrendSlope": "Tendência de Evolução"},
    )
    declined_fig = bar_chart(
        evolution.tail(10).sort_values("TrendSlope"), x="TeamDisplay", y="TrendSlope",
        title="Seleções que Mais Caíram de Rendimento",
        labels={"TeamDisplay": "Seleção", "TrendSlope": "Tendência de Evolução"},
    )

    host = bundle.host_advantage
    host_stats_row = dbc.Row(
        [
            dbc.Col(dbc.Alert(f"Títulos conquistados pelo país-sede: {host['host_title_rate_pct']}% das edições", className="narrative-alert"), md=4),
            dbc.Col(dbc.Alert(f"Aproveitamento médio como sede: {host['host_avg_points_pct']}%", className="narrative-alert"), md=4),
            dbc.Col(dbc.Alert(f"Aproveitamento médio como visitante: {host['non_host_avg_points_pct']}%", className="narrative-alert"), md=4),
        ],
        className="mb-3",
    )

    _display_labels = {
        "Year": "Ano",
        "Stage": "Fase",
        "Home Team Name": "Mandante",
        "Home Team Goals": "Gols M.",
        "Away Team Goals": "Gols V.",
        "Away Team Name": "Visitante",
        "Stadium": "Estádio",
        "Attendance": "Público",
        "AbsGoalDifference": "Dif. de Gols",
    }
    attendances_table = bundle.biggest_attendances.copy()
    attendances_table["Stage"] = attendances_table["Stage"].map(translate_stage)
    attendances_table["Home Team Name"] = attendances_table["Home Team Name"].map(translate_team)
    attendances_table["Away Team Name"] = attendances_table["Away Team Name"].map(translate_team)
    attendances_table = attendances_table.rename(columns=_display_labels)

    routs_table = bundle.biggest_routs.copy()
    routs_table["Stage"] = routs_table["Stage"].map(translate_stage)
    routs_table["Home Team Name"] = routs_table["Home Team Name"].map(translate_team)
    routs_table["Away Team Name"] = routs_table["Away Team Name"].map(translate_team)
    routs_table = routs_table.rename(columns=_display_labels)

    return html.Div(
        [
            html.Div("Insights Automáticos", className="page-title"),
            html.Div("Principais descobertas geradas automaticamente a partir do histórico de Copas do Mundo.", className="page-subtitle"),
            _narrative_cards(bundle.narrative),
            host_stats_row,
            dbc.Row(
                [
                    dbc.Col(html.Div(styled_graph("insights-champions-bar", champions_fig), className="chart-card"), md=6),
                    dbc.Col(html.Div(styled_graph("insights-attack-bar", attack_fig), className="chart-card"), md=6),
                ]
            ),
            dbc.Row(
                [
                    dbc.Col(html.Div(styled_graph("insights-defense-bar", defense_fig), className="chart-card"), md=6),
                    dbc.Col(_sankey_host_champion(host), md=6),
                ]
            ),
            dbc.Row(
                [
                    dbc.Col(html.Div(styled_graph("insights-improved-bar", improved_fig), className="chart-card"), md=6),
                    dbc.Col(html.Div(styled_graph("insights-declined-bar", declined_fig), className="chart-card"), md=6),
                ]
            ),
            dbc.Row(
                [
                    dbc.Col(
                        html.Div(
                            [
                                html.Div("Maiores Públicos", className="section-title"),
                                dash_table.DataTable(
                                    data=attendances_table.to_dict("records"),
                                    columns=[{"name": c, "id": c} for c in attendances_table.columns],
                                    page_size=10,
                                    **_TABLE_STYLE,
                                ),
                            ],
                            className="chart-card",
                        ),
                        md=6,
                    ),
                    dbc.Col(
                        html.Div(
                            [
                                html.Div("Maiores Goleadas", className="section-title"),
                                dash_table.DataTable(
                                    data=routs_table.to_dict("records"),
                                    columns=[{"name": c, "id": c} for c in routs_table.columns],
                                    page_size=10,
                                    **_TABLE_STYLE,
                                ),
                            ],
                            className="chart-card",
                        ),
                        md=6,
                    ),
                ]
            ),
        ]
    )
