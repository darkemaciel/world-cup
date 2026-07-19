"""Evaluation metrics for the champion-prediction models.

Beyond the standard classification metrics, we also report a
domain-specific "champion hit-rate": for each historical World Cup held
out during cross-validation, did the model rank the actual champion #1 (or
within the top 3) among that edition's participants by predicted
probability? This is far more informative than accuracy on a dataset
where >95% of rows are the negative class by construction.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)


def classification_metrics(y_true: np.ndarray, y_pred: np.ndarray, y_proba: np.ndarray) -> dict[str, float]:
    """Compute Accuracy, Precision, Recall, F1, and ROC AUC.

    Args:
        y_true: Ground-truth binary labels.
        y_pred: Hard predicted labels (0/1).
        y_proba: Predicted probability of the positive class.

    Returns:
        Dict of metric name -> value. ROC AUC is ``nan`` if only one class
        is present in ``y_true`` for that fold.
    """
    metrics = {
        "accuracy": accuracy_score(y_true, y_pred),
        "precision": precision_score(y_true, y_pred, zero_division=0),
        "recall": recall_score(y_true, y_pred, zero_division=0),
        "f1": f1_score(y_true, y_pred, zero_division=0),
    }
    try:
        metrics["roc_auc"] = roc_auc_score(y_true, y_proba)
    except ValueError:
        metrics["roc_auc"] = float("nan")
    return metrics


def best_f1_threshold(y_true: np.ndarray, y_proba: np.ndarray) -> float:
    """Find the probability threshold that maximizes F1 on the given data.

    With ~5% positive prevalence, the default 0.5 cutoff often yields zero
    predicted positives even for a good ranking model, so the operating
    threshold is tuned instead of fixed.

    Args:
        y_true: Ground-truth binary labels.
        y_proba: Predicted probability of the positive class.

    Returns:
        The threshold in ``[0, 1]`` that maximizes F1 score.
    """
    candidate_thresholds = np.unique(np.round(y_proba, 4))
    if len(candidate_thresholds) == 0:
        return 0.5
    best_threshold, best_f1 = 0.5, -1.0
    for threshold in candidate_thresholds:
        preds = (y_proba >= threshold).astype(int)
        score = f1_score(y_true, preds, zero_division=0)
        if score > best_f1:
            best_f1, best_threshold = score, float(threshold)
    return best_threshold


def champion_hit_rate(years: pd.Series, y_true: np.ndarray, y_proba: np.ndarray) -> dict[str, float]:
    """Fraction of held-out cups where the true champion is ranked top-1 / top-3.

    Args:
        years: Tournament year for each row (used to group candidates by cup).
        y_true: Ground-truth binary champion labels.
        y_proba: Predicted probability of being champion.

    Returns:
        Dict with ``top1_hit_rate`` and ``top3_hit_rate`` across the cups
        present in ``years``.
    """
    df = pd.DataFrame({"Year": years, "y_true": y_true, "y_proba": y_proba})
    top1_hits, top3_hits, n_cups = 0, 0, 0
    for _, group in df.groupby("Year"):
        if group["y_true"].sum() == 0:
            continue
        n_cups += 1
        ranked = group.sort_values("y_proba", ascending=False).reset_index(drop=True)
        champion_rank = ranked.index[ranked["y_true"] == 1][0]
        if champion_rank == 0:
            top1_hits += 1
        if champion_rank < 3:
            top3_hits += 1
    if n_cups == 0:
        return {"top1_hit_rate": float("nan"), "top3_hit_rate": float("nan")}
    return {
        "top1_hit_rate": round(top1_hits / n_cups, 4),
        "top3_hit_rate": round(top3_hits / n_cups, 4),
    }
