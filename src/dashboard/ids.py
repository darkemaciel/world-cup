"""Centralized component id constants.

Dash requires globally unique component ids across a multi-page app (all
callbacks are registered once at import time, even though only one page's
layout is mounted at a time), so every id used in a callback lives here to
avoid silent collisions between pages.
"""

from __future__ import annotations

# --- Shell / navigation ---------------------------------------------------
SIDEBAR_OFFCANVAS = "sidebar-offcanvas"
SIDEBAR_TOGGLE_BTN = "sidebar-toggle-btn"

# --- História page ---------------------------------------------------------
HISTORY_DECADE_SLIDER = "history-decade-slider"
HISTORY_CHAMPIONS_LINE = "history-champions-line"
HISTORY_TITLES_BAR = "history-titles-bar"
HISTORY_PARTICIPATIONS_BAR = "history-participations-bar"
HISTORY_GOALS_LINE = "history-goals-line"
HISTORY_SUNBURST = "history-sunburst"

# --- Seleções page -----------------------------------------------------
TEAMS_DROPDOWN = "teams-team-dropdown"
TEAMS_STAT_CARDS = "teams-stat-cards"
TEAMS_RADAR = "teams-radar"
TEAMS_EVOLUTION_LINE = "teams-evolution-line"
TEAMS_GOALS_BAR = "teams-goals-bar"
TEAMS_HISTORY_TABLE = "teams-history-table"
TEAMS_EXPORT = "teams-export"

# --- Jogos page --------------------------------------------------------
MATCHES_YEAR_SLIDER = "matches-year-slider"
MATCHES_STAGE_DROPDOWN = "matches-stage-dropdown"
MATCHES_TEAM_DROPDOWN = "matches-team-dropdown"
MATCHES_GOALS_HIST = "matches-goals-hist"
MATCHES_HEATMAP = "matches-heatmap"
MATCHES_SCORELINES_BAR = "matches-scorelines-bar"
MATCHES_RESULTS_BAR = "matches-results-bar"
MATCHES_RESULTS_COUNT_TEXT = "matches-results-count-text"
MATCHES_TABLE = "matches-table"
MATCHES_EXPORT = "matches-export"

# --- Comparação page -----------------------------------------------------
COMPARE_TEAM_A = "compare-team-a"
COMPARE_TEAM_B = "compare-team-b"
COMPARE_RADAR = "compare-radar"
COMPARE_BAR = "compare-bar"
COMPARE_EVOLUTION_LINE = "compare-evolution-line"
COMPARE_TABLE = "compare-table"
COMPARE_WARNING_ALERT = "compare-warning-alert"
COMPARE_DATA_STORE = "compare-data-store"
COMPARE_EXPORT = "compare-export"

# --- Insights page -------------------------------------------------------
INSIGHTS_CHAMPIONS_BAR = "insights-champions-bar"
INSIGHTS_ATTACK_BAR = "insights-attack-bar"
INSIGHTS_DEFENSE_BAR = "insights-defense-bar"
INSIGHTS_IMPROVED_BAR = "insights-improved-bar"
INSIGHTS_DECLINED_BAR = "insights-declined-bar"
INSIGHTS_ATTENDANCE_TABLE = "insights-attendance-table"
INSIGHTS_ROUTS_TABLE = "insights-routs-table"
INSIGHTS_HOST_SANKEY = "insights-host-sankey"

# --- Previsão page ---------------------------------------------------------
PREDICTION_TOPN_SLIDER = "prediction-topn-slider"
PREDICTION_CONTINENT_FILTER = "prediction-continent-filter"
PREDICTION_RANKING_TABLE = "prediction-ranking-table"
PREDICTION_PROBABILITY_BAR = "prediction-probability-bar"
PREDICTION_GAUGE = "prediction-gauge"
PREDICTION_RESULTS_COUNT_TEXT = "prediction-results-count-text"
PREDICTION_DATA_STORE = "prediction-data-store"
PREDICTION_EXPORT = "prediction-export"
PREDICTION_FEATURE_IMPORTANCE_BAR = "prediction-feature-importance-bar"
PREDICTION_SHAP_SUMMARY = "prediction-shap-summary"
