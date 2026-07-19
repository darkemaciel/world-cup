"""CSV export button + Download component pair, reused across pages.

Each page still needs its own short callback wiring the button's
``n_clicks`` (and whatever holds the current DataFrame) to the
``dcc.Download`` output, since the source data differs per page.
"""

from __future__ import annotations

import dash_bootstrap_components as dbc
from dash import dcc, html


def csv_export_group(base_id: str, label: str = "Exportar CSV") -> html.Div:
    """Build a CSV export button paired with its ``dcc.Download`` target.

    Args:
        base_id: Prefix used to derive the button id (``f"{base_id}-btn"``)
            and download id (``f"{base_id}-download"``).
        label: Button text.

    Returns:
        A ``html.Div`` containing the button and the (invisible) download
        component.
    """
    return html.Div(
        [
            dbc.Button(
                [html.I(className="bi bi-download me-2"), label],
                id=f"{base_id}-btn",
                color="secondary",
                outline=True,
                size="sm",
                className="export-btn",
            ),
            dcc.Download(id=f"{base_id}-download"),
        ],
        className="export-btn-group",
    )
