"""Feature-engineering orchestrator: processed CSVs -> feature tables.

Usage:
    python -m src.features.build_features
"""

from __future__ import annotations

import pandas as pd

from src.features.cup_stats import build_cup_stats
from src.features.team_cup_history import build_team_cup_history
from src.features.team_stats import build_team_stats
from src.utils.config import (
    CUP_STATS_FILE,
    PROCESSED_CUPS_FILE,
    PROCESSED_DATA_DIR,
    PROCESSED_MATCHES_FILE,
    TEAM_CUP_HISTORY_FILE,
    TEAM_STATS_FILE,
)
from src.utils.logging_config import get_logger

logger = get_logger(__name__)


def build_all_features() -> dict[str, pd.DataFrame]:
    """Build and persist all feature tables from the cleaned processed data.

    Returns:
        Mapping with keys ``"team_cup_history"``, ``"team_stats"``,
        ``"cup_stats"``.
    """
    PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)

    cups = pd.read_csv(PROCESSED_CUPS_FILE)
    matches = pd.read_csv(PROCESSED_MATCHES_FILE)
    matches["Stage"] = pd.Categorical(
        matches["Stage"],
        categories=[
            "Group Stage",
            "Round of 16",
            "Quarter-finals",
            "Semi-finals",
            "Third Place Match",
            "Final",
        ],
        ordered=True,
    )

    team_cup_history = build_team_cup_history(matches, cups)
    team_stats = build_team_stats(team_cup_history)
    cup_stats = build_cup_stats(cups, matches)

    team_cup_history.to_csv(TEAM_CUP_HISTORY_FILE, index=False, encoding="utf-8")
    team_stats.to_csv(TEAM_STATS_FILE, index=False, encoding="utf-8")
    cup_stats.to_csv(CUP_STATS_FILE, index=False, encoding="utf-8")

    logger.info("Wrote %s (%d rows)", TEAM_CUP_HISTORY_FILE.name, len(team_cup_history))
    logger.info("Wrote %s (%d rows)", TEAM_STATS_FILE.name, len(team_stats))
    logger.info("Wrote %s (%d rows)", CUP_STATS_FILE.name, len(cup_stats))

    return {
        "team_cup_history": team_cup_history,
        "team_stats": team_stats,
        "cup_stats": cup_stats,
    }


if __name__ == "__main__":
    build_all_features()
