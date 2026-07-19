"""Página Início: KPIs gerais e mapa de campeões por país."""

from __future__ import annotations

import dash
import dash_bootstrap_components as dbc
from dash import html

from src.dashboard.components.graph_config import styled_graph
from src.dashboard.components.kpi_card import kpi_card
from src.dashboard.data_loader import load_cup_stats, load_matches, load_team_stats
from src.visualization import build_team_iso3_map, choropleth_chart

dash.register_page(__name__, path="/", name="Início", order=0)


def _kpi_row() -> dbc.Row:
    cup_stats = load_cup_stats()
    matches = load_matches()

    n_editions = len(cup_stats)
    n_champion_countries = cup_stats["Winner"].nunique()
    n_matches = len(matches)
    total_goals = int(matches["TotalGoals"].sum())
    avg_goals = round(matches["TotalGoals"].mean(), 2)
    total_attendance = int(cup_stats["ActualTotalAttendance"].sum())

    cards = [
        kpi_card("Copas Realizadas", f"{n_editions}", icon="bi-trophy-fill", color="primary"),
        kpi_card("Países Campeões", f"{n_champion_countries}", icon="bi-flag-fill", color="success"),
        kpi_card("Total de Partidas", f"{n_matches:,}".replace(",", "."), icon="bi-dribbble", color="info"),
        kpi_card("Total de Gols", f"{total_goals:,}".replace(",", "."), icon="bi-bullseye", color="warning"),
        kpi_card("Média de Gols/Jogo", f"{avg_goals}", icon="bi-graph-up", color="danger"),
        kpi_card(
            "Público Total",
            f"{total_attendance:,}".replace(",", "."),
            icon="bi-people-fill",
            color="secondary",
        ),
    ]
    return dbc.Row([dbc.Col(card, md=4, lg=2, className="mb-3") for card in cards])


def _champions_map() -> html.Div:
    team_stats = load_team_stats()
    champions = team_stats[team_stats["Titles"] > 0].copy()
    iso_map = build_team_iso3_map(champions["Team"].tolist())
    champions["ISO3"] = champions["Team"].map(iso_map)
    champions = champions.dropna(subset=["ISO3"])

    fig = choropleth_chart(
        champions,
        iso3_col="ISO3",
        value_col="Titles",
        hover_name_col="TeamDisplay",
        title="Títulos de Copa do Mundo por País",
        height=480,
    )
    return html.Div(styled_graph("home-champions-map", fig), className="chart-card")


def layout() -> html.Div:
    """Build the Home page layout."""
    return html.Div(
        [
            html.Div("Início", className="page-title"),
            html.Div(
                "Visão geral de todas as Copas do Mundo da FIFA registradas neste conjunto de dados (1930-2014).",
                className="page-subtitle",
            ),
            _kpi_row(),
            _champions_map(),
        ]
    )
