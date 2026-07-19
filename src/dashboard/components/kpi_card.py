"""KPI stat-card component used on the Home and Seleções pages."""

from __future__ import annotations

import dash_bootstrap_components as dbc
from dash import html


def kpi_card(
    label: str,
    value: str,
    *,
    icon: str | None = None,
    delta: str | None = None,
    color: str = "primary",
) -> dbc.Card:
    """Build a single KPI stat card.

    Args:
        label: Metric name (Portuguese), shown small above the value.
        value: Formatted headline value (e.g. ``"20"``, ``"3.386.810"``).
        icon: Optional Bootstrap Icons class (e.g. ``"bi-trophy-fill"``).
        delta: Optional small secondary line under the value.
        color: Bootstrap accent color for the icon badge.

    Returns:
        A ``dbc.Card`` component.
    """
    icon_el = (
        html.Div(html.I(className=f"bi {icon}"), className=f"kpi-icon text-bg-{color}")
        if icon
        else None
    )
    return dbc.Card(
        dbc.CardBody(
            [
                icon_el,
                html.Div(label, className="kpi-label"),
                html.Div(value, className="kpi-value"),
                html.Div(delta, className="kpi-delta") if delta else None,
            ],
            className="kpi-card-body",
        ),
        className="kpi-card shadow-sm",
    )
