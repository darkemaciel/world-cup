"""Train, tune, compare, and select the World Cup champion-prediction model.

Usage:
    python -m src.models.train
"""

from __future__ import annotations

import json
from typing import Any

import numpy as np
import optuna
import pandas as pd
from joblib import dump
from sklearn.compose import ColumnTransformer
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.features.ml_features import FEATURE_COLUMNS
from src.models.evaluate import best_f1_threshold, champion_hit_rate, classification_metrics
from src.models.explain import compute_feature_importance, compute_shap_values
from src.models.model_configs import MODEL_NAMES, build_estimator, default_params, sample_params
from src.utils.config import (
    BEST_MODEL_FILE,
    ML_DATASET_FILE,
    MODEL_COMPARISON_FILE,
    MODEL_METADATA_FILE,
    MODELS_DIR,
    RANDOM_STATE,
    SHAP_VALUES_FILE,
)
from src.utils.logging_config import get_logger

logger = get_logger(__name__)

optuna.logging.set_verbosity(optuna.logging.WARNING)

CATEGORICAL_FEATURES: list[str] = ["Continent"]
TARGET_COLUMN = "IsChampion"
GROUP_COLUMN = "Year"
N_CV_SPLITS = 5
N_OPTUNA_TRIALS = 25


def load_training_data(path=ML_DATASET_FILE) -> tuple[pd.DataFrame, pd.Series, pd.Series]:
    """Load the ML dataset and split into features, target, and CV groups.

    Returns:
        Tuple of ``(X, y, groups)`` where ``X`` has both numeric and
        categorical feature columns, ``y`` is the binary champion label,
        and ``groups`` is the tournament year (for group-aware CV).
    """
    df = pd.read_csv(path)
    X = df[FEATURE_COLUMNS + CATEGORICAL_FEATURES].copy()
    y = df[TARGET_COLUMN].copy()
    groups = df[GROUP_COLUMN].copy()
    return X, y, groups


def build_preprocessor() -> ColumnTransformer:
    """Build the shared numeric-scaling + categorical-encoding preprocessor."""
    return ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), FEATURE_COLUMNS),
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL_FEATURES),
        ]
    )


def build_pipeline(model_name: str, params: dict[str, Any]) -> Pipeline:
    """Build a full preprocessing + estimator pipeline for one model config."""
    return Pipeline(
        steps=[
            ("preprocess", build_preprocessor()),
            ("classifier", build_estimator(model_name, params)),
        ]
    )


def get_cv(n_splits: int = N_CV_SPLITS) -> StratifiedGroupKFold:
    """Group-aware, stratified CV splitter (a cup's teams never split across folds)."""
    return StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=RANDOM_STATE)


def oof_predictions(
    pipeline: Pipeline, X: pd.DataFrame, y: pd.Series, groups: pd.Series, cv: StratifiedGroupKFold
) -> np.ndarray:
    """Generate out-of-fold predicted probabilities for the positive class."""
    oof_proba = np.zeros(len(X))
    for train_idx, test_idx in cv.split(X, y, groups):
        fold_pipeline = Pipeline(steps=pipeline.steps)
        fold_pipeline.fit(X.iloc[train_idx], y.iloc[train_idx])
        oof_proba[test_idx] = fold_pipeline.predict_proba(X.iloc[test_idx])[:, 1]
    return oof_proba


def tune_model(
    model_name: str,
    X: pd.DataFrame,
    y: pd.Series,
    groups: pd.Series,
    cv: StratifiedGroupKFold,
    n_trials: int = N_OPTUNA_TRIALS,
) -> dict[str, Any]:
    """Run an Optuna search maximizing out-of-fold ROC AUC for one model type.

    Returns:
        The best hyperparameter dict found.
    """

    def objective(trial: optuna.Trial) -> float:
        params = sample_params(trial, model_name)
        pipeline = build_pipeline(model_name, params)
        oof_proba = oof_predictions(pipeline, X, y, groups, cv)
        if y.nunique() < 2:
            return 0.0
        from sklearn.metrics import roc_auc_score

        return roc_auc_score(y, oof_proba)

    study = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=RANDOM_STATE))
    study.optimize(objective, n_trials=n_trials, show_progress_bar=False)
    logger.info("[%s] best OOF ROC AUC during tuning: %.4f", model_name, study.best_value)
    return study.best_params if study.best_params else default_params(model_name)


def evaluate_model(
    model_name: str, params: dict[str, Any], X: pd.DataFrame, y: pd.Series, groups: pd.Series, cv: StratifiedGroupKFold
) -> dict[str, Any]:
    """Compute out-of-fold metrics for one tuned model."""
    pipeline = build_pipeline(model_name, params)
    oof_proba = oof_predictions(pipeline, X, y, groups, cv)
    threshold = best_f1_threshold(y.to_numpy(), oof_proba)
    oof_pred = (oof_proba >= threshold).astype(int)

    metrics = classification_metrics(y.to_numpy(), oof_pred, oof_proba)
    hit_rates = champion_hit_rate(groups, y.to_numpy(), oof_proba)

    return {
        "model_name": model_name,
        "params": params,
        "threshold": threshold,
        **metrics,
        **hit_rates,
    }


def select_best_model(comparison: list[dict[str, Any]]) -> dict[str, Any]:
    """Pick the best model by ROC AUC, tie-broken by top-1 champion hit-rate."""
    return max(comparison, key=lambda r: (r["roc_auc"], r["top1_hit_rate"], r["f1"]))


def run_training() -> dict[str, Any]:
    """Run the full train/tune/compare/select pipeline and persist artifacts.

    Returns:
        Dict with the comparison table, selected model name, and metadata.
    """
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    X, y, groups = load_training_data()
    cv = get_cv()

    comparison: list[dict[str, Any]] = []
    tuned_params: dict[str, dict[str, Any]] = {}

    for model_name in MODEL_NAMES:
        logger.info("Tuning %s ...", model_name)
        best_params = tune_model(model_name, X, y, groups, cv)
        tuned_params[model_name] = best_params
        result = evaluate_model(model_name, best_params, X, y, groups, cv)
        comparison.append(result)
        logger.info(
            "[%s] ROC AUC=%.4f F1=%.4f Precision=%.4f Recall=%.4f Top1Hit=%.2f Top3Hit=%.2f",
            model_name,
            result["roc_auc"],
            result["f1"],
            result["precision"],
            result["recall"],
            result["top1_hit_rate"],
            result["top3_hit_rate"],
        )

    best = select_best_model(comparison)
    best_model_name = best["model_name"]
    best_params = best["params"]
    logger.info("Selected best model: %s (ROC AUC=%.4f)", best_model_name, best["roc_auc"])

    final_pipeline = build_pipeline(best_model_name, best_params)
    final_pipeline.fit(X, y)

    feature_importance = compute_feature_importance(final_pipeline, FEATURE_COLUMNS, CATEGORICAL_FEATURES)
    shap_payload = compute_shap_values(final_pipeline, X, FEATURE_COLUMNS, CATEGORICAL_FEATURES, best_model_name)

    dump(final_pipeline, BEST_MODEL_FILE)
    dump(shap_payload, SHAP_VALUES_FILE)

    comparison_df = pd.DataFrame(comparison).drop(columns=["params"])
    comparison_df.to_csv(MODEL_COMPARISON_FILE, index=False)

    metadata = {
        "best_model": best_model_name,
        "best_params": best_params,
        "decision_threshold": best["threshold"],
        "metrics": {k: best[k] for k in ("accuracy", "precision", "recall", "f1", "roc_auc", "top1_hit_rate", "top3_hit_rate")},
        "feature_columns": FEATURE_COLUMNS,
        "categorical_features": CATEGORICAL_FEATURES,
        "feature_importance": feature_importance,
        "n_training_rows": len(X),
        "n_positive_labels": int(y.sum()),
        "cv_splits": N_CV_SPLITS,
        "optuna_trials_per_model": N_OPTUNA_TRIALS,
        "random_state": RANDOM_STATE,
    }
    with open(MODEL_METADATA_FILE, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    logger.info("Wrote %s", BEST_MODEL_FILE.name)
    logger.info("Wrote %s", MODEL_COMPARISON_FILE.name)
    logger.info("Wrote %s", MODEL_METADATA_FILE.name)
    logger.info("Wrote %s", SHAP_VALUES_FILE.name)

    return {"comparison": comparison_df, "best_model_name": best_model_name, "metadata": metadata}


if __name__ == "__main__":
    run_training()
