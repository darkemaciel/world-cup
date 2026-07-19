"""Reusable Plotly chart builders and dark theme for the dashboard."""

from src.visualization.charts import (
    bar_chart,
    heatmap_chart,
    histogram_chart,
    line_chart,
    radar_chart,
    scatter_bubble_chart,
    sunburst_chart,
    treemap_chart,
)
from src.visualization.geo import build_team_iso3_map, resolve_iso3
from src.visualization.specialty import (
    choropleth_chart,
    gauge_chart,
    sankey_chart,
    shap_summary_chart,
)
from src.visualization.theme import (
    CATEGORICAL,
    DIVERGING,
    SEQUENTIAL_BLUE,
    STATUS,
    apply_common_layout,
    empty_state_figure,
    get_categorical_palette,
)

__all__ = [
    "bar_chart",
    "line_chart",
    "histogram_chart",
    "radar_chart",
    "scatter_bubble_chart",
    "heatmap_chart",
    "treemap_chart",
    "sunburst_chart",
    "gauge_chart",
    "choropleth_chart",
    "shap_summary_chart",
    "sankey_chart",
    "resolve_iso3",
    "build_team_iso3_map",
    "CATEGORICAL",
    "SEQUENTIAL_BLUE",
    "DIVERGING",
    "STATUS",
    "get_categorical_palette",
    "apply_common_layout",
    "empty_state_figure",
]
