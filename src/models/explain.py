"""Feature importance and SHAP explainability helpers for the champion model."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
import shap
from sklearn.pipeline import Pipeline

from src.utils.logging_config import get_logger

logger = get_logger(__name__)


def compute_feature_importance(
    pipeline: Pipeline, numeric_features: list[str], categorical_features: list[str]
) -> list[dict[str, Any]]:
    """Extract a ranked global feature-importance list from a fitted pipeline.

    Uses ``feature_importances_`` for tree-based models or ``abs(coef_)``
    for linear models, over the post-preprocessing (one-hot expanded)
    feature space.

    Args:
        pipeline: A fitted ``Pipeline`` with ``"preprocess"`` and
            ``"classifier"`` steps.
        numeric_features: Numeric feature column names (unused directly,
            kept for interface symmetry / future validation).
        categorical_features: Categorical feature column names (ditto).

    Returns:
        List of ``{"feature": ..., "importance": ...}`` dicts, most
        important first.
    """
    preprocessor = pipeline.named_steps["preprocess"]
    classifier = pipeline.named_steps["classifier"]
    feature_names = list(preprocessor.get_feature_names_out())

    if hasattr(classifier, "feature_importances_"):
        importances = np.asarray(classifier.feature_importances_, dtype=float)
    elif hasattr(classifier, "coef_"):
        importances = np.abs(np.asarray(classifier.coef_[0], dtype=float))
    else:
        logger.warning("Classifier exposes no importances; returning zeros")
        importances = np.zeros(len(feature_names))

    order = np.argsort(importances)[::-1]
    return [
        {"feature": feature_names[i], "importance": round(float(importances[i]), 6)}
        for i in order
    ]


def compute_shap_values(
    pipeline: Pipeline,
    X: pd.DataFrame,
    numeric_features: list[str],
    categorical_features: list[str],
    model_name: str,
) -> dict[str, Any]:
    """Compute SHAP values for a fitted pipeline over the training set.

    Args:
        pipeline: A fitted ``Pipeline`` with ``"preprocess"`` and
            ``"classifier"`` steps.
        X: The raw (pre-preprocessing) feature DataFrame used to fit the
            pipeline.
        numeric_features: Numeric feature column names.
        categorical_features: Categorical feature column names.
        model_name: Name of the underlying model (used to pick an
            appropriate SHAP explainer strategy).

    Returns:
        A plain-dict payload (safe to ``joblib.dump``) with the
        transformed feature matrix, feature names, SHAP values for the
        positive ("champion") class, and the explainer's base value.
    """
    preprocessor = pipeline.named_steps["preprocess"]
    classifier = pipeline.named_steps["classifier"]
    feature_names = list(preprocessor.get_feature_names_out())
    X_transformed = preprocessor.transform(X)

    try:
        explainer = shap.Explainer(classifier, X_transformed, feature_names=feature_names)
        explanation = explainer(X_transformed)
        values = np.asarray(explanation.values)
        base_values = np.asarray(explanation.base_values)
    except Exception:
        logger.warning("shap.Explainer failed for %s, falling back to KernelExplainer", model_name)
        background = shap.sample(X_transformed, min(50, len(X_transformed)))
        explainer = shap.KernelExplainer(lambda data: classifier.predict_proba(data)[:, 1], background)
        values = np.asarray(explainer.shap_values(X_transformed))
        base_values = np.asarray(explainer.expected_value)

    if values.ndim == 3:
        # (n_samples, n_features, n_classes) -> keep the positive class slice.
        values = values[:, :, -1]
    if base_values.ndim > 0 and base_values.size > 1:
        base_values = base_values[-1] if base_values.ndim == 1 else base_values[..., -1].mean()

    logger.info("Computed SHAP values for %s: shape=%s", model_name, values.shape)
    return {
        "model_name": model_name,
        "feature_names": feature_names,
        "shap_values": values,
        "base_value": float(np.ravel(base_values)[0]) if np.ravel(base_values).size else 0.0,
        "X_transformed": X_transformed,
    }
