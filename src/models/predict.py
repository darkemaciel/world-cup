"""Generate the next World Cup champion prediction ranking.

Usage:
    python -m src.models.predict

Produces a probabilistic ranking of candidate national teams for the next
World Cup, together with a bootstrap-based confidence interval and a
SHAP-based natural-language justification for each team's ranking.

IMPORTANT: this is a statistical estimate based purely on each team's
historical World Cup record (titles, recent form, goal statistics, host
status, ...). It is NOT a guarantee of the actual outcome. Real-world
predictive power would improve substantially with additional signals not
present in this dataset -- current squad quality, Elo/FIFA rankings, and
recent (non-World-Cup) results. See the README for details.
"""

from __future__ import annotations

import json
from typing import Any

import numpy as np
import pandas as pd
import shap
from joblib import dump, load
from sklearn.pipeline import Pipeline

from src.models.model_configs import build_estimator
from src.models.train import (
    CATEGORICAL_FEATURES,
    build_pipeline,
    load_training_data,
)
from src.utils.config import (
    BEST_MODEL_FILE,
    MODEL_METADATA_FILE,
    NEXT_CUP_CANDIDATES_FILE,
    NEXT_WORLD_CUP_YEAR,
    PREDICTIONS_FILE,
    RANDOM_STATE,
)
from src.utils.i18n import translate_continent, translate_team
from src.utils.logging_config import get_logger

logger = get_logger(__name__)

N_BOOTSTRAP = 150
CI_LOWER_PCT = 5
CI_UPPER_PCT = 95
TOP_K_JUSTIFICATION_FEATURES = 4

#: Human-readable (Portuguese) description of each raw feature, used to
#: turn SHAP contributions into a natural-language justification.
FEATURE_LABELS_PT: dict[str, str] = {
    "ParticipationsBefore": "experiência acumulada em Copas do Mundo",
    "TitlesBefore": "quantidade de títulos conquistados",
    "RunnerUpsBefore": "histórico de vice-campeonatos",
    "ThirdPlacesBefore": "histórico de terceiros lugares",
    "FourthPlacesBefore": "histórico de quartos lugares",
    "SemifinalsBefore": "frequência em semifinais",
    "QuarterfinalsBefore": "frequência em quartas de final",
    "WinsBefore": "número histórico de vitórias",
    "DrawsBefore": "número histórico de empates",
    "LossesBefore": "número histórico de derrotas",
    "MatchesPlayedBefore": "volume de jogos disputados",
    "GoalsForBefore": "gols marcados historicamente",
    "GoalsAgainstBefore": "gols sofridos historicamente",
    "GoalDifferenceBefore": "saldo de gols histórico",
    "AvgGoalsForBefore": "média histórica de gols marcados",
    "AvgGoalsAgainstBefore": "média histórica de gols sofridos",
    "WinRateBefore": "taxa histórica de vitórias",
    "AproveitamentoBefore": "aproveitamento histórico de pontos",
    "LastCupPointsPct": "desempenho na última Copa disputada",
    "RollingPointsPct3": "desempenho médio nas últimas 3 Copas",
    "RollingPointsPct5": "desempenho médio nas últimas 5 Copas",
    "RollingTitles3": "títulos nas últimas 3 Copas",
    "RollingTitles5": "títulos nas últimas 5 Copas",
    "TrendSlopeBefore": "tendência de evolução de desempenho",
    "YearsSinceLastTitle": "tempo desde o último título",
    "YearsSinceLastAppearance": "regularidade de classificação",
    "IsHost": "fator de jogar em casa (país-sede)",
}


def _feature_label(raw_name: str) -> str:
    """Map a (possibly one-hot-encoded) transformed feature name to Portuguese."""
    if raw_name.startswith("cat__Continent_"):
        continent = raw_name.replace("cat__Continent_", "")
        return f"confederação/continente ({translate_continent(continent)})"
    name = raw_name.replace("num__", "")
    return FEATURE_LABELS_PT.get(name, name)


def load_best_pipeline() -> tuple[Pipeline, dict[str, Any]]:
    """Load the persisted best model pipeline and its metadata."""
    pipeline = load(BEST_MODEL_FILE)
    with open(MODEL_METADATA_FILE, "r", encoding="utf-8") as f:
        metadata = json.load(f)
    return pipeline, metadata


def predict_raw_probabilities(pipeline: Pipeline, candidates: pd.DataFrame, feature_cols: list[str]) -> np.ndarray:
    """Predict the raw (un-normalized) champion probability for each candidate."""
    X = candidates[feature_cols + CATEGORICAL_FEATURES]
    return pipeline.predict_proba(X)[:, 1]


def normalize_probabilities(raw_proba: np.ndarray) -> np.ndarray:
    """Rescale raw per-team probabilities so they sum to 100% across candidates."""
    total = raw_proba.sum()
    if total <= 0:
        return np.full_like(raw_proba, 1.0 / len(raw_proba))
    return raw_proba / total


def bootstrap_confidence_intervals(
    model_name: str,
    params: dict[str, Any],
    candidates: pd.DataFrame,
    feature_cols: list[str],
    n_bootstrap: int = N_BOOTSTRAP,
) -> pd.DataFrame:
    """Bootstrap the training data to estimate a confidence interval per team.

    Refits the winning model architecture on ``n_bootstrap`` resamples of
    the training set and records the resulting *normalized* probability
    for each candidate team each time, then reports the 5th/95th
    percentiles as an approximate confidence interval.

    Args:
        model_name: Name of the winning model architecture.
        params: Its tuned hyperparameters.
        candidates: Candidate feature rows for the next World Cup.
        feature_cols: Numeric feature column names.
        n_bootstrap: Number of bootstrap resamples.

    Returns:
        DataFrame indexed like ``candidates`` with ``CI_Lower`` and
        ``CI_Upper`` columns (normalized probability percentage points).
    """
    X_train, y_train, _groups = load_training_data()
    X_candidates = candidates[feature_cols + CATEGORICAL_FEATURES]

    rng = np.random.default_rng(RANDOM_STATE)
    n = len(X_train)
    samples = np.zeros((n_bootstrap, len(candidates)))

    successful = 0
    attempts = 0
    max_attempts = n_bootstrap * 3
    while successful < n_bootstrap and attempts < max_attempts:
        attempts += 1
        idx = rng.integers(0, n, size=n)
        y_sample = y_train.iloc[idx]
        if y_sample.nunique() < 2:
            continue
        pipeline = build_pipeline(model_name, params)
        pipeline.fit(X_train.iloc[idx], y_sample)
        raw = pipeline.predict_proba(X_candidates)[:, 1]
        samples[successful] = normalize_probabilities(raw) * 100
        successful += 1

    samples = samples[:successful]
    logger.info("Bootstrap completed: %d/%d successful resamples", successful, n_bootstrap)

    ci_lower = np.percentile(samples, CI_LOWER_PCT, axis=0)
    ci_upper = np.percentile(samples, CI_UPPER_PCT, axis=0)
    return pd.DataFrame({"CI_Lower": ci_lower, "CI_Upper": ci_upper})


def compute_candidate_shap(
    pipeline: Pipeline, candidates: pd.DataFrame, feature_cols: list[str]
) -> tuple[np.ndarray, list[str]]:
    """Compute SHAP values explaining each candidate's predicted probability.

    Args:
        pipeline: Fitted best-model pipeline.
        candidates: Candidate feature rows.
        feature_cols: Numeric feature column names.

    Returns:
        Tuple of ``(shap_values, feature_names)`` where ``shap_values`` has
        shape ``(n_candidates, n_features)`` for the positive class.
    """
    preprocessor = pipeline.named_steps["preprocess"]
    classifier = pipeline.named_steps["classifier"]
    feature_names = list(preprocessor.get_feature_names_out())

    X_train, _y, _g = load_training_data()
    background = preprocessor.transform(X_train)
    X_candidates_transformed = preprocessor.transform(candidates[feature_cols + CATEGORICAL_FEATURES])

    try:
        explainer = shap.Explainer(classifier, background, feature_names=feature_names)
        explanation = explainer(X_candidates_transformed)
        values = np.asarray(explanation.values)
    except Exception:
        logger.warning("shap.Explainer failed for candidates, falling back to KernelExplainer")
        bg_sample = shap.sample(background, min(50, len(background)))
        explainer = shap.KernelExplainer(lambda data: classifier.predict_proba(data)[:, 1], bg_sample)
        values = np.asarray(explainer.shap_values(X_candidates_transformed))

    if values.ndim == 3:
        values = values[:, :, -1]
    return values, feature_names


def build_justification(shap_row: np.ndarray, feature_names: list[str], top_k: int = TOP_K_JUSTIFICATION_FEATURES) -> str:
    """Turn one candidate's SHAP contributions into a Portuguese justification sentence."""
    order = np.argsort(shap_row)[::-1]
    top_positive = [i for i in order if shap_row[i] > 0][:top_k]
    if not top_positive:
        return "Nenhum fator histórico forte foi identificado; probabilidade baseada no perfil geral do time."
    labels = [_feature_label(feature_names[i]) for i in top_positive]
    return "O modelo atribui maior chance a este time principalmente devido a: " + "; ".join(labels) + "."


def generate_predictions() -> pd.DataFrame:
    """Run the full prediction pipeline and persist the ranking to disk.

    Returns:
        Final ranking DataFrame with normalized probabilities, confidence
        intervals, and justification text, sorted by probability descending.
    """
    pipeline, metadata = load_best_pipeline()
    feature_cols = metadata["feature_columns"]
    model_name = metadata["best_model"]
    params = metadata["best_params"]

    candidates = pd.read_csv(NEXT_CUP_CANDIDATES_FILE)

    raw_proba = predict_raw_probabilities(pipeline, candidates, feature_cols)
    normalized = normalize_probabilities(raw_proba) * 100

    ci = bootstrap_confidence_intervals(model_name, params, candidates, feature_cols)
    shap_values, feature_names = compute_candidate_shap(pipeline, candidates, feature_cols)
    justifications = [build_justification(shap_values[i], feature_names) for i in range(len(candidates))]

    result = pd.DataFrame(
        {
            "Team": candidates["Team"],
            "TeamDisplay": candidates["Team"].map(translate_team),
            "Continent": candidates["Continent"],
            "IsHost": candidates["IsHost"].astype(bool),
            "RawScore": raw_proba,
            "ProbabilityPct": normalized.round(2),
            "CI_Lower": ci["CI_Lower"].round(2),
            "CI_Upper": ci["CI_Upper"].round(2),
            "Justification": justifications,
            "TitlesBefore": candidates["TitlesBefore"],
            "RollingPointsPct5": candidates["RollingPointsPct5"],
        }
    )
    result = result.sort_values("ProbabilityPct", ascending=False).reset_index(drop=True)
    result["Rank"] = result.index + 1

    result.to_csv(PREDICTIONS_FILE, index=False, encoding="utf-8")
    logger.info("Wrote %s (%d candidate teams for %d)", PREDICTIONS_FILE.name, len(result), NEXT_WORLD_CUP_YEAR)
    logger.info("Top 5: %s", result[["Team", "ProbabilityPct"]].head(5).to_dict("records"))

    return result


if __name__ == "__main__":
    generate_predictions()
