"""One-off custom Plotly figures that don't fit the generic chart builders."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from src.visualization.theme import (
    CATEGORICAL,
    CHART_SURFACE,
    GRIDLINE,
    INK_MUTED,
    INK_PRIMARY,
    INK_SECONDARY,
    SEQUENTIAL_BLUE,
    STATUS,
    apply_common_layout,
)


def gauge_chart(
    value: float,
    *,
    title: str = "",
    max_value: float = 100.0,
    reference: float | None = None,
    suffix: str = "%",
    height: int = 320,
) -> go.Figure:
    """Build a gauge/indicator chart (e.g. top-team championship probability).

    Args:
        value: Current value to display.
        title: Chart title.
        max_value: Upper bound of the gauge scale.
        reference: Optional reference value (e.g. average) shown as a delta.
        suffix: Unit suffix appended to the number.
        height: Figure height in pixels.

    Returns:
        A configured ``go.Figure``.
    """
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number" + ("+delta" if reference is not None else ""),
            value=value,
            number=dict(suffix=suffix, font=dict(color=INK_PRIMARY, size=36)),
            delta=dict(reference=reference, increasing=dict(color=STATUS["good"]))
            if reference is not None
            else None,
            gauge=dict(
                axis=dict(range=[0, max_value], tickcolor=INK_MUTED, tickfont=dict(color=INK_MUTED)),
                bar=dict(color=CATEGORICAL[0]),
                bgcolor=CHART_SURFACE,
                borderwidth=1,
                bordercolor=GRIDLINE,
                steps=[
                    {"range": [0, max_value * 0.33], "color": "#262624"},
                    {"range": [max_value * 0.33, max_value * 0.66], "color": "#2f2f2c"},
                    {"range": [max_value * 0.66, max_value], "color": "#39392f"},
                ],
            ),
        )
    )
    return apply_common_layout(fig, title=title, height=height, show_legend=False)


def choropleth_chart(
    df: pd.DataFrame,
    iso3_col: str,
    value_col: str,
    *,
    hover_name_col: str | None = None,
    title: str = "",
    colorscale: list | None = None,
    height: int = 460,
) -> go.Figure:
    """Build a world choropleth map colored by ``value_col``.

    Args:
        df: Source data, one row per country (rows with no ISO3 code
            should already be filtered out by the caller).
        iso3_col: Column with 3-letter ISO country codes.
        value_col: Numeric column to color by.
        hover_name_col: Optional column shown as the hover title.
        title: Chart title.
        colorscale: Plotly colorscale; defaults to the sequential blue ramp.
        height: Figure height in pixels.

    Returns:
        A configured ``go.Figure``.
    """
    fig = go.Figure(
        go.Choropleth(
            locations=df[iso3_col],
            z=df[value_col],
            text=df[hover_name_col] if hover_name_col else df[iso3_col],
            colorscale=colorscale or SEQUENTIAL_BLUE,
            colorbar=dict(title=value_col, tickfont=dict(color=INK_MUTED)),
            marker_line_color=GRIDLINE,
            marker_line_width=0.5,
        )
    )
    fig.update_geos(
        bgcolor=CHART_SURFACE,
        showframe=False,
        showcoastlines=False,
        showcountries=True,
        countrycolor="#38382f",
        landcolor="#33332c",
        oceancolor=CHART_SURFACE,
        showocean=True,
        projection_type="natural earth",
        scope="world",
        fitbounds=False,
        resolution=110,
    )
    return apply_common_layout(fig, title=title, height=height, show_legend=False)


def shap_summary_chart(
    shap_values: np.ndarray,
    feature_names: list[str],
    feature_values: np.ndarray,
    *,
    top_n: int = 15,
    title: str = "",
    height: int = 520,
) -> go.Figure:
    """Build a beeswarm-style SHAP summary chart from raw SHAP arrays.

    Args:
        shap_values: Array of shape ``(n_samples, n_features)``.
        feature_names: Length-``n_features`` list of (transformed) feature names.
        feature_values: Array of shape ``(n_samples, n_features)`` with the
            underlying (post-preprocessing) feature values, used to color
            each point by "feature value" as in a standard SHAP plot.
        top_n: Number of top features (by mean |SHAP|) to display.
        title: Chart title.
        height: Figure height in pixels.

    Returns:
        A configured ``go.Figure``.
    """
    mean_abs = np.abs(shap_values).mean(axis=0)
    top_idx = np.argsort(mean_abs)[::-1][:top_n]

    fig = go.Figure()
    rng = np.random.default_rng(42)
    for row_position, feature_idx in enumerate(top_idx):
        y_vals = shap_values[:, feature_idx]
        jitter = rng.uniform(-0.35, 0.35, size=len(y_vals))
        colors = feature_values[:, feature_idx]
        fig.add_trace(
            go.Scatter(
                x=y_vals,
                y=[row_position + j for j in jitter],
                mode="markers",
                marker=dict(
                    size=6,
                    color=colors,
                    colorscale=SEQUENTIAL_BLUE,
                    showscale=row_position == 0,
                    colorbar=dict(title="valor da feature", tickfont=dict(color=INK_MUTED)) if row_position == 0 else None,
                    line=dict(width=0),
                ),
                name=feature_names[feature_idx],
                showlegend=False,
                hovertemplate=f"{feature_names[feature_idx]}<br>SHAP: %{{x:.3f}}<extra></extra>",
            )
        )

    fig.update_layout(
        yaxis=dict(
            tickmode="array",
            tickvals=list(range(len(top_idx))),
            ticktext=[feature_names[i] for i in top_idx],
            tickfont=dict(color=INK_SECONDARY, size=10),
            autorange="reversed",
        ),
        xaxis=dict(title="Impacto no SHAP (contribuição para a probabilidade)"),
    )
    return apply_common_layout(fig, title=title, height=height, show_legend=False)


def sankey_chart(
    labels: list[str],
    source: list[int],
    target: list[int],
    value: list[int],
    *,
    title: str = "",
    height: int = 420,
) -> go.Figure:
    """Build a Sankey diagram from pre-computed node/link arrays."""
    fig = go.Figure(
        go.Sankey(
            node=dict(
                label=labels,
                color=[CATEGORICAL[i % len(CATEGORICAL)] for i in range(len(labels))],
                pad=16,
                thickness=16,
                line=dict(color=GRIDLINE, width=0.5),
            ),
            link=dict(source=source, target=target, value=value, color="rgba(255,255,255,0.08)"),
        )
    )
    return apply_common_layout(fig, title=title, height=height, show_legend=False)
