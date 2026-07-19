"""Dark-theme Plotly template and validated color palette for the dashboard.

Colors come from the project's validated dark data-viz palette: an 8-hue
categorical order with adjacent-pair CVD separation checked (worst-case
delta-E 8.4 in dark mode against a ``#1a1a19`` surface). The order is the
color-blind-safety mechanism itself -- never reorder or reuse a slot for a
different series meaning.
"""

from __future__ import annotations

import logging

import plotly.graph_objects as go
import plotly.io as pio

logger = logging.getLogger(__name__)

# --- Surfaces & ink -------------------------------------------------------
CHART_SURFACE = "#1a1a19"
PAGE_PLANE = "#0d0d0d"
INK_PRIMARY = "#ffffff"
INK_SECONDARY = "#c3c2b7"
INK_MUTED = "#898781"
GRIDLINE = "#2c2c2a"
AXIS_LINE = "#383835"

# --- Categorical palette (fixed order -- do not reorder or cycle) --------
CATEGORICAL: list[str] = [
    "#3987e5",  # 1 blue
    "#008300",  # 2 green
    "#d55181",  # 3 magenta
    "#c98500",  # 4 yellow
    "#199e70",  # 5 aqua
    "#d95926",  # 6 orange
    "#9085e9",  # 7 violet
    "#e66767",  # 8 red
]

# --- Sequential (blue) ramp, near-zero -> saturated -----------------------
SEQUENTIAL_BLUE: list[list] = [
    [0.0, "#cde2fb"],
    [0.16, "#9ec5f4"],
    [0.33, "#5598e7"],
    [0.5, "#3987e5"],
    [0.66, "#256abf"],
    [0.83, "#184f95"],
    [1.0, "#0d366b"],
]

# --- Diverging (blue <-> red, gray midpoint) ------------------------------
DIVERGING: list[list] = [
    [0.0, "#3987e5"],
    [0.5, "#383835"],
    [1.0, "#e66767"],
]

# --- Status palette (fixed -- never reused for series identity) ----------
STATUS: dict[str, str] = {
    "good": "#0ca30c",
    "warning": "#fab219",
    "serious": "#ec835a",
    "critical": "#d03b3b",
}

TEMPLATE_NAME = "worldcup_dark"


def get_categorical_palette(n: int | None = None) -> list[str]:
    """Return the first ``n`` categorical colors, in fixed order.

    Args:
        n: Number of colors requested. Values above 8 are capped (a 9th
            series should be folded into "Outros" rather than assigned a
            generated hue).

    Returns:
        List of hex color strings.
    """
    if n is None:
        return list(CATEGORICAL)
    if n > len(CATEGORICAL):
        logger.warning("Requested %d categorical colors, capping at %d", n, len(CATEGORICAL))
    return CATEGORICAL[: min(n, len(CATEGORICAL))]


def build_template() -> go.layout.Template:
    """Build the shared dark Plotly template used across the whole dashboard."""
    axis_common = dict(
        gridcolor=GRIDLINE,
        linecolor=AXIS_LINE,
        zerolinecolor=AXIS_LINE,
        tickfont=dict(color=INK_MUTED, size=11),
        title=dict(font=dict(color=INK_SECONDARY, size=12)),
        automargin=True,
    )
    layout = go.Layout(
        paper_bgcolor=CHART_SURFACE,
        plot_bgcolor=CHART_SURFACE,
        font=dict(family="system-ui, -apple-system, 'Segoe UI', sans-serif", color=INK_PRIMARY, size=12),
        title=dict(font=dict(color=INK_PRIMARY, size=15), x=0.02, xanchor="left", y=0.98, yanchor="top", pad=dict(b=10)),
        colorway=CATEGORICAL,
        xaxis=axis_common,
        yaxis=axis_common,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.1,
            xanchor="left",
            x=0,
            font=dict(color=INK_SECONDARY, size=11),
            bgcolor="rgba(0,0,0,0)",
        ),
        hoverlabel=dict(bgcolor="#262624", font=dict(color=INK_PRIMARY, size=12), bordercolor=AXIS_LINE),
        margin=dict(l=48, r=24, t=80, b=44),
    )
    return go.layout.Template(layout=layout)


pio.templates[TEMPLATE_NAME] = build_template()
pio.templates.default = TEMPLATE_NAME


def apply_common_layout(
    fig: go.Figure,
    *,
    title: str = "",
    height: int = 380,
    show_legend: bool | None = None,
) -> go.Figure:
    """Apply shared title/height/legend rules to a figure as the final build step.

    Args:
        fig: Figure to finalize.
        title: Chart title (Portuguese, supplied by the calling page).
        height: Figure height in pixels.
        show_legend: Force legend visibility. If ``None``, the legend is
            shown only when the figure has 2+ traces.

    Returns:
        The same figure, mutated in place, for chaining.
    """
    if show_legend is None:
        show_legend = len(fig.data) > 1
    fig.update_layout(title=title, height=height, showlegend=show_legend)
    return fig


def empty_state_figure(message: str = "Nenhum dado para os filtros selecionados.") -> go.Figure:
    """Return a blank, annotated figure for empty-result callbacks (never crash)."""
    fig = go.Figure()
    fig.add_annotation(
        text=message,
        xref="paper",
        yref="paper",
        x=0.5,
        y=0.5,
        showarrow=False,
        font=dict(color=INK_MUTED, size=14),
    )
    fig.update_layout(
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
        height=380,
    )
    return fig
