"""Sidebar navigation, built from Dash's page registry."""

from __future__ import annotations

import dash
import dash_bootstrap_components as dbc
from dash import Input, Output, State, callback, html

from src.dashboard.ids import SIDEBAR_OFFCANVAS, SIDEBAR_TOGGLE_BTN

_ICON_MAP: dict[str, str] = {
    "Início": "bi-house-door-fill",
    "História": "bi-clock-history",
    "Seleções": "bi-flag-fill",
    "Jogos": "bi-dribbble",
    "Comparação": "bi-bar-chart-line-fill",
    "Insights": "bi-lightbulb-fill",
    "Previsão": "bi-magic",
}


def _nav_links() -> list[dbc.NavLink]:
    pages = sorted(dash.page_registry.values(), key=lambda p: p.get("order", 0))
    links = []
    for page in pages:
        icon = _ICON_MAP.get(page["name"], "bi-circle-fill")
        links.append(
            dbc.NavLink(
                [html.I(className=f"bi {icon} me-2"), page["name"]],
                href=page["relative_path"],
                active="exact",
                className="sidebar-link",
            )
        )
    return links


def _brand() -> html.Div:
    return html.Div(
        [
            html.I(className="bi bi-trophy-fill brand-icon"),
            html.Div(
                [
                    html.Div("World Cup", className="brand-title"),
                    html.Div("Analytics", className="brand-subtitle"),
                ]
            ),
        ],
        className="sidebar-brand",
    )


def sidebar_nav_content() -> dbc.Nav:
    """Build the navigation links list, derived from ``dash.page_registry``."""
    return dbc.Nav(_nav_links(), vertical=True, pills=True, className="sidebar-nav")


def render_sidebar() -> html.Div:
    """Build the permanent desktop sidebar (hidden below the ``lg`` breakpoint)."""
    return html.Div(
        [_brand(), sidebar_nav_content()],
        className="sidebar d-none d-lg-flex",
    )


def render_navbar_toggle() -> html.Div:
    """Build the mobile top navbar with a hamburger button opening an offcanvas."""
    return html.Div(
        [
            dbc.Navbar(
                dbc.Container(
                    [
                        dbc.Button(
                            html.I(className="bi bi-list"),
                            id=SIDEBAR_TOGGLE_BTN,
                            color="dark",
                            className="sidebar-toggle-btn",
                        ),
                        html.Span(
                            [html.I(className="bi bi-trophy-fill me-2"), "World Cup Analytics"],
                            className="navbar-brand-mobile",
                        ),
                    ],
                    fluid=True,
                    className="d-flex align-items-center",
                ),
                color="dark",
                dark=True,
                className="d-lg-none mobile-navbar",
            ),
            dbc.Offcanvas(
                [_brand(), sidebar_nav_content()],
                id=SIDEBAR_OFFCANVAS,
                is_open=False,
                className="sidebar-offcanvas",
            ),
        ]
    )


@callback(
    Output(SIDEBAR_OFFCANVAS, "is_open"),
    Input(SIDEBAR_TOGGLE_BTN, "n_clicks"),
    State(SIDEBAR_OFFCANVAS, "is_open"),
    prevent_initial_call=True,
)
def _toggle_sidebar(n_clicks: int | None, is_open: bool) -> bool:
    return not is_open
