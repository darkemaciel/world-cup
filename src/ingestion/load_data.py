"""Raw data ingestion for the FIFA World Cup datasets.

Responsible only for reading the raw CSV files into memory with the correct
encoding/dtypes and basic structural validation. No business-rule cleaning
happens here -- that is the responsibility of ``src.processing``.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.utils.config import RAW_CUPS_FILE, RAW_MATCHES_FILE, RAW_PLAYERS_FILE
from src.utils.logging_config import get_logger

logger = get_logger(__name__)


class DataIngestionError(RuntimeError):
    """Raised when a raw source file is missing, empty, or malformed."""


def _read_csv_safely(path: Path, required_columns: set[str]) -> pd.DataFrame:
    """Read a CSV file and validate that expected columns are present.

    Args:
        path: Path to the CSV file.
        required_columns: Column names that must exist in the file.

    Returns:
        The loaded DataFrame.

    Raises:
        DataIngestionError: If the file does not exist, is empty, or is
            missing required columns.
    """
    if not path.exists():
        raise DataIngestionError(f"Raw data file not found: {path}")

    try:
        df = pd.read_csv(path, encoding="utf-8", encoding_errors="replace")
    except pd.errors.EmptyDataError as exc:
        raise DataIngestionError(f"Raw data file is empty: {path}") from exc
    except Exception as exc:  # noqa: BLE001 - surface as a domain error
        raise DataIngestionError(f"Failed to read {path}: {exc}") from exc

    missing = required_columns - set(df.columns)
    if missing:
        raise DataIngestionError(f"{path.name} is missing expected columns: {missing}")

    logger.info("Loaded %s: %d rows, %d columns", path.name, len(df), len(df.columns))
    return df


def load_world_cups(path: Path = RAW_CUPS_FILE) -> pd.DataFrame:
    """Load the tournament-level ``WorldCups.csv`` dataset.

    Args:
        path: Path to the raw file. Defaults to the project's configured
            raw data location.

    Returns:
        Raw tournament-level DataFrame, one row per World Cup edition.
    """
    required = {
        "Year",
        "Country",
        "Winner",
        "Runners-Up",
        "Third",
        "Fourth",
        "GoalsScored",
        "QualifiedTeams",
        "MatchesPlayed",
        "Attendance",
    }
    return _read_csv_safely(path, required)


def load_matches(path: Path = RAW_MATCHES_FILE) -> pd.DataFrame:
    """Load the match-level ``WorldCupMatches.csv`` dataset.

    Args:
        path: Path to the raw file. Defaults to the project's configured
            raw data location.

    Returns:
        Raw match-level DataFrame, one row per match (including a large
        number of fully-empty trailing rows present in the source file).
    """
    required = {
        "Year",
        "Stage",
        "Home Team Name",
        "Home Team Goals",
        "Away Team Goals",
        "Away Team Name",
        "Attendance",
        "MatchID",
    }
    return _read_csv_safely(path, required)


def load_players(path: Path = RAW_PLAYERS_FILE) -> pd.DataFrame:
    """Load the player/lineup-level ``WorldCupPlayers.csv`` dataset.

    This dataset is not required by the core analytics pipeline but is
    made available for future feature extensions (e.g. squad-based
    features for the prediction model).

    Args:
        path: Path to the raw file. Defaults to the project's configured
            raw data location.

    Returns:
        Raw player-appearance DataFrame.
    """
    required = {"MatchID", "Team Initials", "Player Name", "Position"}
    return _read_csv_safely(path, required)


def load_all(
    cups_path: Path = RAW_CUPS_FILE,
    matches_path: Path = RAW_MATCHES_FILE,
    players_path: Path = RAW_PLAYERS_FILE,
) -> dict[str, pd.DataFrame]:
    """Load all three raw datasets in one call.

    Returns:
        Mapping with keys ``"cups"``, ``"matches"``, ``"players"``.
    """
    return {
        "cups": load_world_cups(cups_path),
        "matches": load_matches(matches_path),
        "players": load_players(players_path),
    }
