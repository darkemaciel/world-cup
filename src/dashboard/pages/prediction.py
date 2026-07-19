"""Página Previsão: ranking probabilístico do próximo campeão da Copa do Mundo."""

from __future__ import annotations

import dash
import dash_bootstrap_components as dbc
import numpy as np
from dash import Input, Output, State, callback, dash_table, dcc, html

from src.dashboard import ids
from src.dashboard.components.export_button import csv_export_group
from src.dashboard.components.graph_config import styled_graph
from src.dashboard.data_loader import load_model_comparison, load_model_metadata, load_predictions, load_shap_bundle
from src.dashboard.data_transforms import humanize_feature_name
from src.utils.config import LAST_KNOWN_CUP_YEAR, NEXT_WORLD_CUP_HOSTS, NEXT_WORLD_CUP_YEAR
from src.utils.i18n import CONTINENT_PT, translate_team
from src.visualization import bar_chart, empty_state_figure, gauge_chart, shap_summary_chart

dash.register_page(__name__, path="/previsao", name="Previsão", order=6)

_TABLE_STYLE = dict(
    style_as_list_view=True,
    style_header={"backgroundColor": "#262624", "color": "#ffffff", "fontWeight": "600"},
    style_cell={"backgroundColor": "#1a1a19", "color": "#c3c2b7", "border": "1px solid #2c2c2a"},
)

_MODEL_DISPLAY_NAMES = {
    "logistic_regression": "Regressão Logística",
    "random_forest": "Random Forest",
    "xgboost": "XGBoost",
    "lightgbm": "LightGBM",
    "catboost": "CatBoost",
}


def _disclaimer() -> dbc.Alert:
    hosts = ", ".join(translate_team(h) for h in NEXT_WORLD_CUP_HOSTS)
    return dbc.Alert(
        [
            html.I(className="bi bi-exclamation-triangle-fill me-2"),
            html.Strong("Aviso importante: "),
            f"esta previsão é uma estimativa estatística baseada exclusivamente no histórico de Copas do Mundo "
            f"disponível neste conjunto de dados (edições de 1930 a {LAST_KNOWN_CUP_YEAR}) e NÃO é uma garantia "
            f"do resultado real da Copa de {NEXT_WORLD_CUP_YEAR} (sediada por {hosts}). Os dados não incluem as "
            f"edições de 2018 e 2022, o que limita a precisão do modelo. Fatores como elenco atual, lesões, "
            f"forma recente e ranking FIFA/Elo não foram utilizados. Ver a seção de melhorias futuras no README.",
        ],
        className="disclaimer-alert mb-3",
    )


def _model_comparison_table() -> html.Div:
    comparison = load_model_comparison()
    comparison = comparison.copy()
    comparison["model_name"] = comparison["model_name"].map(lambda m: _MODEL_DISPLAY_NAMES.get(m, m))
    comparison = comparison.rename(
        columns={
            "model_name": "Modelo",
            "accuracy": "Acurácia",
            "precision": "Precisão",
            "recall": "Recall",
            "f1": "F1-Score",
            "roc_auc": "ROC AUC",
            "top1_hit_rate": "Acerto Top-1",
            "top3_hit_rate": "Acerto Top-3",
        }
    )
    for col in ["Acurácia", "Precisão", "Recall", "F1-Score", "ROC AUC", "Acerto Top-1", "Acerto Top-3"]:
        comparison[col] = comparison[col].round(3)
    return html.Div(
        [
            html.Div("Comparação de Modelos (validação cruzada out-of-fold)", className="section-title"),
            dash_table.DataTable(
                data=comparison.to_dict("records"),
                columns=[{"name": c, "id": c} for c in comparison.columns],
                **_TABLE_STYLE,
            ),
        ],
        className="chart-card",
    )


def _feature_importance_fig():
    metadata = load_model_metadata()
    importance = metadata["feature_importance"][:15]
    import pandas as pd

    df = pd.DataFrame(importance)
    df["FeatureLabel"] = df["feature"].map(humanize_feature_name)
    return bar_chart(
        df,
        x="importance",
        y="FeatureLabel",
        orientation="h",
        sort_desc=True,
        title="Importância das Features (modelo vencedor)",
        labels={"importance": "Importância", "FeatureLabel": "Feature"},
        height=480,
    )


def _shap_fig():
    bundle = load_shap_bundle()
    feature_labels = [humanize_feature_name(name) for name in bundle["feature_names"]]
    return shap_summary_chart(
        bundle["shap_values"],
        feature_labels,
        bundle["X_transformed"],
        top_n=15,
        title="SHAP Summary Plot (impacto das features no modelo)",
    )


def layout() -> html.Div:
    """Build the Previsão page layout."""
    metadata = load_model_metadata()
    model_label = _MODEL_DISPLAY_NAMES.get(metadata["best_model"], metadata["best_model"])
    metrics = metadata["metrics"]

    continent_options = [{"label": pt, "value": en} for en, pt in CONTINENT_PT.items() if en != "Unknown"]

    return html.Div(
        [
            html.Div(f"Previsão: Campeão da Copa do Mundo de {NEXT_WORLD_CUP_YEAR}", className="page-title"),
            html.Div(
                f"Ranking probabilístico gerado pelo modelo vencedor: {model_label} "
                f"(ROC AUC={metrics['roc_auc']:.3f}, Acerto Top-3={metrics['top3_hit_rate']:.0%}).",
                className="page-subtitle",
            ),
            _disclaimer(),
            dbc.Row(
                [
                    dbc.Col(
                        [
                            html.Label("Número de seleções no ranking", className="mb-1"),
                            dcc.Slider(id=ids.PREDICTION_TOPN_SLIDER, min=5, max=50, step=5, value=15, marks=None,
                                       tooltip={"placement": "bottom", "always_visible": True}),
                        ],
                        md=6,
                    ),
                    dbc.Col(
                        [
                            html.Label("Filtrar por continente", className="mb-1"),
                            dcc.Dropdown(id=ids.PREDICTION_CONTINENT_FILTER, options=continent_options, multi=True,
                                         placeholder="Todos os continentes", className="dashboard-dropdown"),
                        ],
                        md=6,
                    ),
                ],
                className="filter-row",
            ),
            html.Div(id=ids.PREDICTION_RESULTS_COUNT_TEXT, className="page-subtitle"),
            dbc.Row(
                [
                    dbc.Col(html.Div(styled_graph(ids.PREDICTION_GAUGE, empty_state_figure()), className="chart-card"), md=4),
                    dbc.Col(
                        html.Div(styled_graph(ids.PREDICTION_PROBABILITY_BAR, empty_state_figure()), className="chart-card"),
                        md=8,
                    ),
                ]
            ),
            html.Div(
                [
                    html.Div("Ranking Completo", className="section-title"),
                    csv_export_group(ids.PREDICTION_EXPORT, "Exportar ranking (CSV)"),
                    dash_table.DataTable(
                        id=ids.PREDICTION_RANKING_TABLE,
                        page_size=15,
                        style_as_list_view=True,
                        style_header={"backgroundColor": "#262624", "color": "#ffffff", "fontWeight": "600"},
                        style_cell={
                            "backgroundColor": "#1a1a19",
                            "color": "#c3c2b7",
                            "border": "1px solid #2c2c2a",
                            "textAlign": "left",
                            "whiteSpace": "normal",
                        },
                        sort_action="native",
                    ),
                    dcc.Store(id=ids.PREDICTION_DATA_STORE),
                ],
                className="chart-card",
            ),
            dbc.Row(
                [
                    dbc.Col(html.Div(styled_graph(ids.PREDICTION_FEATURE_IMPORTANCE_BAR, _feature_importance_fig()), className="chart-card"), md=6),
                    dbc.Col(html.Div(styled_graph(ids.PREDICTION_SHAP_SUMMARY, _shap_fig()), className="chart-card"), md=6),
                ]
            ),
            _model_comparison_table(),
        ]
    )


@callback(
    Output(ids.PREDICTION_RANKING_TABLE, "data"),
    Output(ids.PREDICTION_RANKING_TABLE, "columns"),
    Output(ids.PREDICTION_PROBABILITY_BAR, "figure"),
    Output(ids.PREDICTION_GAUGE, "figure"),
    Output(ids.PREDICTION_RESULTS_COUNT_TEXT, "children"),
    Output(ids.PREDICTION_DATA_STORE, "data"),
    Input(ids.PREDICTION_TOPN_SLIDER, "value"),
    Input(ids.PREDICTION_CONTINENT_FILTER, "value"),
)
def _update_prediction(top_n: int, continents: list[str] | None):
    predictions = load_predictions()
    filtered = predictions[predictions["Continent"].isin(continents)] if continents else predictions
    filtered = filtered.sort_values("ProbabilityPct", ascending=False).head(top_n or 15)

    if filtered.empty:
        empty = empty_state_figure()
        return [], [], empty, empty, "Nenhuma seleção encontrada para os filtros selecionados.", None

    filtered = filtered.copy()
    filtered["ErrorMargin"] = np.maximum(
        filtered["ProbabilityPct"] - filtered["CI_Lower"], filtered["CI_Upper"] - filtered["ProbabilityPct"]
    )

    bar_fig = bar_chart(
        filtered,
        x="TeamDisplay",
        y="ProbabilityPct",
        error_y="ErrorMargin",
        sort_desc=True,
        title="Ranking de Probabilidade (%) com Intervalo de Confiança",
        labels={"TeamDisplay": "Seleção", "ProbabilityPct": "Probabilidade (%)"},
        height=420,
    )

    top_team = filtered.iloc[0]
    gauge_fig = gauge_chart(
        top_team["ProbabilityPct"],
        title=f"Favorito: {top_team['TeamDisplay']}",
        max_value=max(filtered["ProbabilityPct"].max() * 1.3, 10),
        reference=filtered["ProbabilityPct"].mean(),
    )

    filtered["IsHostDisplay"] = filtered["IsHost"].map({True: "Sim", False: "Não"})

    table_cols = ["Rank", "TeamDisplay", "ContinentDisplay", "ProbabilityPct", "CI_Lower", "CI_Upper", "TitlesBefore", "IsHostDisplay", "Justification"]
    table_labels = {
        "Rank": "#",
        "TeamDisplay": "Seleção",
        "ContinentDisplay": "Continente",
        "ProbabilityPct": "Probabilidade (%)",
        "CI_Lower": "IC 5%",
        "CI_Upper": "IC 95%",
        "TitlesBefore": "Títulos Anteriores",
        "IsHostDisplay": "País-Sede",
        "Justification": "Justificativa do Modelo",
    }
    table_df = filtered[table_cols].rename(columns=table_labels)
    columns = [{"name": c, "id": c} for c in table_df.columns]

    count_text = f"{len(filtered)} seleções exibidas."

    return table_df.to_dict("records"), columns, bar_fig, gauge_fig, count_text, filtered.to_dict("records")


@callback(
    Output(f"{ids.PREDICTION_EXPORT}-download", "data"),
    Input(f"{ids.PREDICTION_EXPORT}-btn", "n_clicks"),
    State(ids.PREDICTION_DATA_STORE, "data"),
    prevent_initial_call=True,
)
def _export_predictions(n_clicks, stored_data):
    if not n_clicks or not stored_data:
        return dash.no_update
    import pandas as pd

    df = pd.DataFrame(stored_data)
    return dcc.send_data_frame(df.to_csv, f"previsao_copa_{NEXT_WORLD_CUP_YEAR}.csv", index=False)
