"""Team name -> ISO3 country code resolution, for choropleth maps.

Historical/dissolved teams (Soviet Union, Czechoslovakia, ...) and the four
UK home nations (which share a single ISO3 code) are handled with explicit
overrides rather than left to fuzzy matching.
"""

from __future__ import annotations

import pycountry

from src.utils.logging_config import get_logger

logger = get_logger(__name__)

#: Teams with no unambiguous modern ISO3 code (dissolved states) map to None
#: and are simply excluded from choropleth maps.
_NO_MODERN_CODE = {
    "Soviet Union",
    "Czechoslovakia",
    "Yugoslavia",
    "East Germany",
    "Zaire",
    "Dutch East Indies",
    "Serbia and Montenegro",
}

#: Manual overrides for names pycountry's fuzzy search gets wrong or that
#: need a specific historical-football convention (all four UK home nations
#: share the United Kingdom's ISO3 code for mapping purposes).
_MANUAL_OVERRIDES: dict[str, str] = {
    "England": "GBR",
    "Scotland": "GBR",
    "Wales": "GBR",
    "Northern Ireland": "GBR",
    "South Korea": "KOR",
    "North Korea": "PRK",
    "Iran": "IRN",
    "Russia": "RUS",
    "United States": "USA",
    "Republic of Ireland": "IRL",
    "Cote d'Ivoire": "CIV",
    "Czech Republic": "CZE",
    "Trinidad and Tobago": "TTO",
    "United Arab Emirates": "ARE",
    "Bosnia and Herzegovina": "BIH",
}


def resolve_iso3(team_name: str) -> str | None:
    """Resolve a team name to its 3-letter ISO country code.

    Args:
        team_name: Canonical (English) team name as used in the processed
            datasets.

    Returns:
        ISO3 code, or ``None`` if the team is a dissolved state with no
        unambiguous modern equivalent.
    """
    if team_name in _NO_MODERN_CODE:
        return None
    if team_name in _MANUAL_OVERRIDES:
        return _MANUAL_OVERRIDES[team_name]
    try:
        matches = pycountry.countries.search_fuzzy(team_name)
        return matches[0].alpha_3
    except LookupError:
        logger.warning("Could not resolve ISO3 code for team: %s", team_name)
        return None


def build_team_iso3_map(team_names: list[str]) -> dict[str, str | None]:
    """Build a ``{team_name: iso3_or_None}`` map for a list of team names."""
    return {name: resolve_iso3(name) for name in team_names}
