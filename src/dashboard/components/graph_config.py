"""Shared dcc.Graph configuration (enables PNG export via Plotly's modebar)."""

from __future__ import annotations

from dash import dcc
from plotly.graph_objects import Figure

GRAPH_CONFIG: dict = {
    "displaylogo": False,
    "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d"],
    "toImageButtonOptions": {
        "format": "png",
        "filename": "worldcup_analytics_chart",
        "scale": 2,
    },
}


def styled_graph(id_: str, figure: Figure, **kwargs) -> dcc.Graph:
    """Build a ``dcc.Graph`` with the shared export-enabled config applied.

    Args:
        id_: Component id.
        figure: The Plotly figure to render.
        **kwargs: Extra kwargs forwarded to ``dcc.Graph`` (e.g. ``className``).

    Returns:
        A configured ``dcc.Graph`` component.
    """
    return dcc.Graph(id=id_, figure=figure, config=GRAPH_CONFIG, **kwargs)
