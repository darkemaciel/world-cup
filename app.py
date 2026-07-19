"""FIFA World Cup Analytics -- Dash application entry point.

Usage:
    python app.py
"""

from __future__ import annotations

import dash
import dash_bootstrap_components as dbc
from dash import html

from src.dashboard.components.sidebar import render_navbar_toggle, render_sidebar
from src.utils.config import PROJECT_ROOT
from src.utils.logging_config import get_logger

logger = get_logger(__name__)

_BOOTSTRAP_ICONS = "/assets/vendor/bootstrap-icons/bootstrap-icons.css"

app = dash.Dash(
    __name__,
    use_pages=True,
    pages_folder=str(PROJECT_ROOT / "src" / "dashboard" / "pages"),
    external_stylesheets=[dbc.themes.CYBORG, _BOOTSTRAP_ICONS],
    assets_ignore=r"vendor/.*",
    suppress_callback_exceptions=True,
    title="FIFA World Cup Analytics",
    update_title=None,
)
server = app.server

app.layout = html.Div(
    [
        render_navbar_toggle(),
        render_sidebar(),
        html.Div(dash.page_container, className="content-area"),
    ],
    className="app-shell",
)

if __name__ == "__main__":
    logger.info("Starting FIFA World Cup Analytics dashboard")
    app.run(debug=True)
