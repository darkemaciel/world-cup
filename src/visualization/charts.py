"""Generic, reusable Plotly chart builders shared across dashboard pages.

Every builder returns a plain ``go.Figure`` (no page-specific logic), reads
colors exclusively from :mod:`src.visualization.theme`, and finishes with
:func:`src.visualization.theme.apply_common_layout`.
"""

from __future__ import annotations

from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from src.visualization.theme import (
    CATEGORICAL,
    GRIDLINE,
    INK_MUTED,
    INK_PRIMARY,
    SEQUENTIAL_BLUE,
    apply_common_layout,
    get_categorical_palette,
)


def bar_chart(
    df: pd.DataFrame,
    x: str,
    y: str,
    *,
    color: str | None = None,
    orientation: str = "v",
    barmode: str = "group",
    text: str | None = None,
    error_y: str | None = None,
    sort_desc: bool = False,
    top_n: int | None = None,
    title: str = "",
    labels: dict[str, str] | None = None,
    height: int = 380,
) -> go.Figure:
    """Build a bar chart, optionally sorted/truncated and grouped by color.

    Args:
        df: Source data.
        x: Column for the x-axis (category axis if ``orientation="h"``).
        y: Column for the y-axis (value axis if ``orientation="h"``).
        color: Optional column to split bars into colored groups.
        orientation: ``"v"`` (vertical) or ``"h"`` (horizontal).
        barmode: Plotly barmode (``"group"``, ``"stack"``, ``"relative"``).
        text: Optional column to render as on-bar labels.
        error_y: Optional column with symmetric error-bar magnitude.
        sort_desc: If True, sort by the value column descending.
        top_n: If set, keep only the top N rows after sorting.
        title: Chart title.
        labels: Axis-label overrides (``{"col": "Label"}``).
        height: Figure height in pixels.

    Returns:
        A configured ``go.Figure``.
    """
    value_col = y if orientation == "v" else x
    data = df.copy()
    if sort_desc:
        data = data.sort_values(value_col, ascending=False)
    if top_n:
        data = data.head(top_n)

    fig = px.bar(
        data,
        x=x,
        y=y,
        color=color,
        orientation=orientation,
        barmode=barmode,
        text=text,
        error_y=error_y if orientation == "v" else None,
        error_x=error_y if orientation == "h" else None,
        labels=labels or {},
        color_discrete_sequence=get_categorical_palette(data[color].nunique()) if color else get_categorical_palette(1),
    )
    fig.update_traces(marker_line_width=0)
    if text:
        fig.update_traces(textposition="outside", textfont=dict(color=INK_MUTED, size=10))
    return apply_common_layout(fig, title=title, height=height)


def line_chart(
    df: pd.DataFrame,
    x: str,
    y: str,
    *,
    color: str | None = None,
    markers: bool = True,
    title: str = "",
    labels: dict[str, str] | None = None,
    height: int = 380,
) -> go.Figure:
    """Build a line chart, one line per ``color`` group if provided.

    Args:
        df: Source data.
        x: Column for the x-axis (typically ``Year``).
        y: Column for the y-axis.
        color: Optional column to split into multiple lines.
        markers: Whether to draw point markers on the line.
        title: Chart title.
        labels: Axis-label overrides.
        height: Figure height in pixels.

    Returns:
        A configured ``go.Figure``.
    """
    fig = px.line(
        df,
        x=x,
        y=y,
        color=color,
        markers=markers,
        labels=labels or {},
        color_discrete_sequence=get_categorical_palette(df[color].nunique()) if color else get_categorical_palette(1),
    )
    fig.update_traces(line=dict(width=2))
    return apply_common_layout(fig, title=title, height=height)


def histogram_chart(
    df: pd.DataFrame,
    x: str,
    *,
    nbins: int | None = None,
    color: str | None = None,
    title: str = "",
    labels: dict[str, str] | None = None,
    height: int = 380,
) -> go.Figure:
    """Build a histogram of a numeric column, optionally split by color."""
    fig = px.histogram(
        df,
        x=x,
        nbins=nbins,
        color=color,
        labels=labels or {},
        color_discrete_sequence=get_categorical_palette(df[color].nunique()) if color else get_categorical_palette(1),
        barmode="group",
    )
    fig.update_traces(marker_line_width=0)
    return apply_common_layout(fig, title=title, height=height)


def radar_chart(
    categories: list[str],
    series: dict[str, list[float]],
    *,
    title: str = "",
    height: int = 420,
) -> go.Figure:
    """Build an overlaid radar (polar) chart, one filled trace per series.

    Args:
        categories: Axis labels around the radar (shared by all series).
        series: Mapping of series name -> list of values (same order/length
            as ``categories``). Capped at 4 series for readability.
        title: Chart title.
        height: Figure height in pixels.

    Returns:
        A configured ``go.Figure``.
    """
    if len(series) > 4:
        series = dict(list(series.items())[:4])

    fig = go.Figure()
    palette = get_categorical_palette(len(series))
    for (name, values), color in zip(series.items(), palette):
        closed_values = list(values) + [values[0]]
        closed_categories = categories + [categories[0]]
        fig.add_trace(
            go.Scatterpolar(
                r=closed_values,
                theta=closed_categories,
                name=name,
                fill="toself",
                fillcolor=_hex_to_rgba(color, 0.15),
                line=dict(color=color, width=2),
            )
        )
    fig.update_layout(
        polar=dict(
            bgcolor="rgba(0,0,0,0)",
            radialaxis=dict(visible=True, gridcolor=GRIDLINE, tickfont=dict(color=INK_MUTED, size=9)),
            angularaxis=dict(gridcolor=GRIDLINE, tickfont=dict(color=INK_PRIMARY, size=11)),
        )
    )
    return apply_common_layout(fig, title=title, height=height, show_legend=len(series) > 1)


def _hex_to_rgba(hex_color: str, alpha: float) -> str:
    hex_color = hex_color.lstrip("#")
    r, g, b = tuple(int(hex_color[i : i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{alpha})"


def scatter_bubble_chart(
    df: pd.DataFrame,
    x: str,
    y: str,
    *,
    size: str | None = None,
    color: str | None = None,
    text: str | None = None,
    title: str = "",
    labels: dict[str, str] | None = None,
    height: int = 420,
) -> go.Figure:
    """Build a scatter/bubble chart with optional size and color encoding."""
    fig = px.scatter(
        df,
        x=x,
        y=y,
        size=size,
        color=color,
        text=text,
        labels=labels or {},
        color_discrete_sequence=get_categorical_palette(df[color].nunique()) if color else get_categorical_palette(1),
    )
    fig.update_traces(marker=dict(line=dict(width=1, color=GRIDLINE)))
    if text:
        fig.update_traces(textposition="top center", textfont=dict(color=INK_MUTED, size=9))
    return apply_common_layout(fig, title=title, height=height)


def heatmap_chart(
    matrix: pd.DataFrame,
    *,
    title: str = "",
    colorscale: list[Any] | None = None,
    zlabel: str = "",
    height: int = 420,
) -> go.Figure:
    """Build a heatmap from an already-pivoted DataFrame (index=rows, columns=cols)."""
    fig = go.Figure(
        data=go.Heatmap(
            z=matrix.values,
            x=[str(c) for c in matrix.columns],
            y=[str(i) for i in matrix.index],
            colorscale=colorscale or SEQUENTIAL_BLUE,
            colorbar=dict(title=zlabel, tickfont=dict(color=INK_MUTED)),
            hoverongaps=False,
        )
    )
    return apply_common_layout(fig, title=title, height=height, show_legend=False)


def treemap_chart(
    df: pd.DataFrame,
    path: list[str],
    values: str,
    *,
    color: str | None = None,
    title: str = "",
    height: int = 420,
) -> go.Figure:
    """Build a treemap over a hierarchical ``path`` of columns."""
    fig = px.treemap(
        df,
        path=path,
        values=values,
        color=color,
        color_discrete_sequence=get_categorical_palette(),
    )
    fig.update_traces(marker=dict(line=dict(width=1, color=GRIDLINE)))
    return apply_common_layout(fig, title=title, height=height, show_legend=False)


def sunburst_chart(
    df: pd.DataFrame,
    path: list[str],
    values: str,
    *,
    color: str | None = None,
    title: str = "",
    height: int = 480,
) -> go.Figure:
    """Build a sunburst chart over a hierarchical ``path`` of columns."""
    fig = px.sunburst(
        df,
        path=path,
        values=values,
        color=color,
        color_discrete_sequence=get_categorical_palette(),
    )
    fig.update_traces(marker=dict(line=dict(width=1, color=GRIDLINE)))
    return apply_common_layout(fig, title=title, height=height, show_legend=False)
