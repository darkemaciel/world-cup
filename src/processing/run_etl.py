"""ETL orchestrator: raw CSVs -> cleaned, analysis-ready CSVs in data/processed.

Usage:
    python -m src.processing.run_etl
"""

from __future__ import annotations

import pandas as pd

from src.ingestion.load_data import load_matches, load_world_cups
from src.processing.clean_cups import clean_cups
from src.processing.clean_matches import clean_matches
from src.utils.config import (
    PROCESSED_CUPS_FILE,
    PROCESSED_DATA_DIR,
    PROCESSED_MATCHES_FILE,
)
from src.utils.logging_config import get_logger

logger = get_logger(__name__)


def run_etl() -> dict[str, pd.DataFrame]:
    """Run the full ETL pipeline and persist cleaned datasets to disk.

    Returns:
        Mapping with keys ``"cups"`` and ``"matches"`` containing the
        cleaned DataFrames.
    """
    PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)

    logger.info("Starting ETL pipeline")

    raw_cups = load_world_cups()
    raw_matches = load_matches()

    cups = clean_cups(raw_cups)
    matches = clean_matches(raw_matches)

    cups.to_csv(PROCESSED_CUPS_FILE, index=False, encoding="utf-8")
    matches.to_csv(PROCESSED_MATCHES_FILE, index=False, encoding="utf-8")

    logger.info("Wrote %s (%d rows)", PROCESSED_CUPS_FILE.name, len(cups))
    logger.info("Wrote %s (%d rows)", PROCESSED_MATCHES_FILE.name, len(matches))
    logger.info("ETL pipeline complete")

    return {"cups": cups, "matches": matches}


if __name__ == "__main__":
    run_etl()
