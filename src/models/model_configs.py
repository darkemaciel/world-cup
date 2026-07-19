"""Model registry: candidate estimators and their Optuna search spaces.

Every candidate model is wrapped so the training pipeline can treat them
uniformly: build an unfitted estimator from a params dict, and sample a
params dict from an Optuna trial.
"""

from __future__ import annotations

from typing import Any, Callable

import optuna
from catboost import CatBoostClassifier
from lightgbm import LGBMClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from xgboost import XGBClassifier

from src.utils.config import RANDOM_STATE

MODEL_NAMES: list[str] = [
    "logistic_regression",
    "random_forest",
    "xgboost",
    "lightgbm",
    "catboost",
]

_ESTIMATOR_BUILDERS: dict[str, Callable[[dict[str, Any]], Any]] = {
    "logistic_regression": lambda p: LogisticRegression(
        random_state=RANDOM_STATE, class_weight="balanced", max_iter=2000, **p
    ),
    "random_forest": lambda p: RandomForestClassifier(
        random_state=RANDOM_STATE, class_weight="balanced", n_jobs=-1, **p
    ),
    "xgboost": lambda p: XGBClassifier(
        random_state=RANDOM_STATE,
        eval_metric="logloss",
        n_jobs=-1,
        **p,
    ),
    "lightgbm": lambda p: LGBMClassifier(
        random_state=RANDOM_STATE, class_weight="balanced", n_jobs=-1, verbosity=-1, **p
    ),
    "catboost": lambda p: CatBoostClassifier(
        random_state=RANDOM_STATE, auto_class_weights="Balanced", verbose=False, **p
    ),
}


def build_estimator(model_name: str, params: dict[str, Any]) -> Any:
    """Instantiate an unfitted estimator of the given type with ``params``.

    Args:
        model_name: One of :data:`MODEL_NAMES`.
        params: Hyperparameters to pass through to the estimator.

    Returns:
        An unfitted scikit-learn-compatible classifier.
    """
    return _ESTIMATOR_BUILDERS[model_name](params)


def sample_params(trial: optuna.Trial, model_name: str) -> dict[str, Any]:
    """Sample a hyperparameter dict from an Optuna trial for ``model_name``."""
    if model_name == "logistic_regression":
        return {
            "C": trial.suggest_float("C", 1e-3, 10.0, log=True),
            "penalty": "l2",
            "solver": "lbfgs",
        }
    if model_name == "random_forest":
        return {
            "n_estimators": trial.suggest_int("n_estimators", 100, 500, step=50),
            "max_depth": trial.suggest_int("max_depth", 2, 10),
            "min_samples_leaf": trial.suggest_int("min_samples_leaf", 1, 8),
            "max_features": trial.suggest_categorical("max_features", ["sqrt", "log2", None]),
        }
    if model_name == "xgboost":
        pos_weight = trial.suggest_float("scale_pos_weight", 1.0, 20.0)
        return {
            "n_estimators": trial.suggest_int("n_estimators", 100, 400, step=50),
            "max_depth": trial.suggest_int("max_depth", 2, 6),
            "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.3, log=True),
            "subsample": trial.suggest_float("subsample", 0.6, 1.0),
            "colsample_bytree": trial.suggest_float("colsample_bytree", 0.6, 1.0),
            "scale_pos_weight": pos_weight,
            "reg_lambda": trial.suggest_float("reg_lambda", 1e-3, 10.0, log=True),
        }
    if model_name == "lightgbm":
        return {
            "n_estimators": trial.suggest_int("n_estimators", 100, 400, step=50),
            "max_depth": trial.suggest_int("max_depth", 2, 8),
            "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.3, log=True),
            "num_leaves": trial.suggest_int("num_leaves", 7, 63),
            "min_child_samples": trial.suggest_int("min_child_samples", 3, 20),
            "subsample": trial.suggest_float("subsample", 0.6, 1.0),
            "colsample_bytree": trial.suggest_float("colsample_bytree", 0.6, 1.0),
        }
    if model_name == "catboost":
        return {
            "iterations": trial.suggest_int("iterations", 100, 400, step=50),
            "depth": trial.suggest_int("depth", 2, 8),
            "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.3, log=True),
            "l2_leaf_reg": trial.suggest_float("l2_leaf_reg", 1.0, 10.0, log=True),
        }
    raise ValueError(f"Unknown model_name: {model_name}")


def default_params(model_name: str) -> dict[str, Any]:
    """Reasonable fixed defaults, used before/without Optuna tuning."""
    defaults = {
        "logistic_regression": {"C": 1.0, "penalty": "l2", "solver": "lbfgs"},
        "random_forest": {"n_estimators": 300, "max_depth": 5, "min_samples_leaf": 2},
        "xgboost": {
            "n_estimators": 200,
            "max_depth": 3,
            "learning_rate": 0.05,
            "scale_pos_weight": 10.0,
        },
        "lightgbm": {"n_estimators": 200, "max_depth": 4, "learning_rate": 0.05},
        "catboost": {"iterations": 200, "depth": 4, "learning_rate": 0.05},
    }
    return defaults[model_name]
