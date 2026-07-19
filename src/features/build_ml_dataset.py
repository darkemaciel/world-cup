"""Build and persist the ML training dataset and next-cup candidate rows.

Usage:
    python -m src.features.build_ml_dataset
"""

from __future__ import annotations

import pandas as pd

from src.features.ml_features import build_ml_dataset, build_next_cup_candidates
from src.utils.config import (
    ML_DATASET_FILE,
    NEXT_CUP_CANDIDATES_FILE,
    TEAM_CUP_HISTORY_FILE,
)
from src.utils.logging_config import get_logger

logger = get_logger(__name__)


def run() -> dict[str, pd.DataFrame]:
    """Build the ML dataset and next-cup candidates, writing both to disk."""
    team_cup_history = pd.read_csv(TEAM_CUP_HISTORY_FILE)

    ml_dataset = build_ml_dataset(team_cup_history)
    candidates = build_next_cup_candidates(team_cup_history)

    ml_dataset.to_csv(ML_DATASET_FILE, index=False, encoding="utf-8")
    candidates.to_csv(NEXT_CUP_CANDIDATES_FILE, index=False, encoding="utf-8")

    logger.info("Wrote %s (%d rows)", ML_DATASET_FILE.name, len(ml_dataset))
    logger.info("Wrote %s (%d rows)", NEXT_CUP_CANDIDATES_FILE.name, len(candidates))

    return {"ml_dataset": ml_dataset, "candidates": candidates}


if __name__ == "__main__":
    run()
