"""Central path and constant configuration for the World Cup Analytics project.

All modules should import paths from here instead of hard-coding strings,
so the project can be relocated or repackaged without touching business logic.
"""

from __future__ import annotations

from pathlib import Path

# --- Project root ---------------------------------------------------------
PROJECT_ROOT: Path = Path(__file__).resolve().parents[2]

# --- Data directories -------------------------------------------------------
DATA_DIR: Path = PROJECT_ROOT / "data"
RAW_DATA_DIR: Path = DATA_DIR / "raw"
PROCESSED_DATA_DIR: Path = DATA_DIR / "processed"
EXTERNAL_DATA_DIR: Path = DATA_DIR / "external"

# --- Raw source files ---------------------------------------------------
RAW_CUPS_FILE: Path = RAW_DATA_DIR / "WorldCups.csv"
RAW_MATCHES_FILE: Path = RAW_DATA_DIR / "WorldCupMatches.csv"
RAW_PLAYERS_FILE: Path = RAW_DATA_DIR / "WorldCupPlayers.csv"

# --- Processed output files ----------------------------------------------
PROCESSED_CUPS_FILE: Path = PROCESSED_DATA_DIR / "world_cups_clean.csv"
PROCESSED_MATCHES_FILE: Path = PROCESSED_DATA_DIR / "matches_clean.csv"
TEAM_STATS_FILE: Path = PROCESSED_DATA_DIR / "team_stats.csv"
TEAM_CUP_HISTORY_FILE: Path = PROCESSED_DATA_DIR / "team_cup_history.csv"
CUP_STATS_FILE: Path = PROCESSED_DATA_DIR / "cup_stats.csv"
ML_DATASET_FILE: Path = PROCESSED_DATA_DIR / "ml_dataset.csv"
NEXT_CUP_CANDIDATES_FILE: Path = PROCESSED_DATA_DIR / "next_cup_candidates.csv"
PREDICTIONS_FILE: Path = PROCESSED_DATA_DIR / "next_cup_predictions.csv"

# --- Model artifacts ---------------------------------------------------
MODELS_DIR: Path = PROJECT_ROOT / "models"
BEST_MODEL_FILE: Path = MODELS_DIR / "best_model.joblib"
MODEL_METADATA_FILE: Path = MODELS_DIR / "model_metadata.json"
MODEL_COMPARISON_FILE: Path = MODELS_DIR / "model_comparison.csv"
SHAP_VALUES_FILE: Path = MODELS_DIR / "shap_values.joblib"

# --- Reports -----------------------------------------------------------
REPORTS_DIR: Path = PROJECT_ROOT / "reports"

# --- Logs ----------------------------------------------------------------
LOGS_DIR: Path = PROJECT_ROOT / "logs"

# --- Domain constants -----------------------------------------------------
NEXT_WORLD_CUP_YEAR: int = 2026
NEXT_WORLD_CUP_HOSTS: tuple[str, ...] = ("United States", "Canada", "Mexico")
LAST_KNOWN_CUP_YEAR: int = 2014  # last edition present in this historical dataset

RANDOM_STATE: int = 42

# Historical -> standardized country/team name mapping.
# The raw dataset uses names that changed over time (dissolved states,
# alternate spellings, FIFA code inconsistencies). We standardize to the
# modern common name so a team's history can be aggregated consistently.
TEAM_NAME_MAPPING: dict[str, str] = {
    "Germany FR": "Germany",
    "German DR": "East Germany",
    "IR Iran": "Iran",
    "Iran, IR": "Iran",
    "Korea Republic": "South Korea",
    "Korea DPR": "North Korea",
    "Korea": "South Korea",  # host-country field for the 2002 "Korea/Japan" co-hosted edition
    "China PR": "China",
    "USA": "United States",
    'rn">United Arab Emirates': "United Arab Emirates",
    'rn">Bosnia and Herzegovina': "Bosnia and Herzegovina",
    'rn">Republic of Ireland': "Republic of Ireland",
    'rn">Serbia and Montenegro': "Serbia and Montenegro",
    'rn">Trinidad and Tobago': "Trinidad and Tobago",
    "C�te d'Ivoire": "Cote d'Ivoire",
    "Soviet Union": "Soviet Union",
    "Czechoslovakia": "Czechoslovakia",
    "Yugoslavia": "Yugoslavia",
    "Zaire": "Zaire",
    "Dutch East Indies": "Dutch East Indies",
}

# City field in the raw matches file has the same "rn\">" scraping-artifact
# prefix bug affecting a handful of country names above.
CITY_PREFIX_BUG = 'rn">'
