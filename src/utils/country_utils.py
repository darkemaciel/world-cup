"""Country name standardization and continent lookup helpers.

The raw World Cup datasets mix modern country names with names of
now-dissolved states (Czechoslovakia, Soviet Union, Yugoslavia, East
Germany, Zaire, Dutch East Indies). Rather than losing that history by
force-merging them into a modern successor state, we keep them as distinct
"teams" (matching FIFA's own historical record-keeping) and simply attach a
continent label to every one of them so continent-level aggregations work.
"""

from __future__ import annotations

#: Confederation-style continent grouping for every team name that appears
#: in the dataset after :data:`src.utils.config.TEAM_NAME_MAPPING` has been
#: applied.
TEAM_CONTINENT_MAP: dict[str, str] = {
    # Africa
    "Algeria": "Africa",
    "Angola": "Africa",
    "Cameroon": "Africa",
    "Cote d'Ivoire": "Africa",
    "Egypt": "Africa",
    "Ghana": "Africa",
    "Morocco": "Africa",
    "Nigeria": "Africa",
    "Senegal": "Africa",
    "South Africa": "Africa",
    "Togo": "Africa",
    "Tunisia": "Africa",
    "Zaire": "Africa",
    # Asia
    "China": "Asia",
    "Iran": "Asia",
    "Iraq": "Asia",
    "Israel": "Asia",
    "Japan": "Asia",
    "North Korea": "Asia",
    "South Korea": "Asia",
    "Kuwait": "Asia",
    "Saudi Arabia": "Asia",
    "United Arab Emirates": "Asia",
    "Dutch East Indies": "Asia",
    # Oceania
    "Australia": "Oceania",
    "New Zealand": "Oceania",
    # North & Central America / Caribbean
    "Canada": "North America",
    "Costa Rica": "North America",
    "Cuba": "North America",
    "El Salvador": "North America",
    "Haiti": "North America",
    "Honduras": "North America",
    "Jamaica": "North America",
    "Mexico": "North America",
    "Trinidad and Tobago": "North America",
    "United States": "North America",
    # South America
    "Argentina": "South America",
    "Bolivia": "South America",
    "Brazil": "South America",
    "Chile": "South America",
    "Colombia": "South America",
    "Ecuador": "South America",
    "Paraguay": "South America",
    "Peru": "South America",
    "Uruguay": "South America",
    # Europe
    "Austria": "Europe",
    "Belgium": "Europe",
    "Bosnia and Herzegovina": "Europe",
    "Bulgaria": "Europe",
    "Croatia": "Europe",
    "Czech Republic": "Europe",
    "Czechoslovakia": "Europe",
    "Denmark": "Europe",
    "England": "Europe",
    "France": "Europe",
    "East Germany": "Europe",
    "Germany": "Europe",
    "Greece": "Europe",
    "Hungary": "Europe",
    "Italy": "Europe",
    "Netherlands": "Europe",
    "Northern Ireland": "Europe",
    "Norway": "Europe",
    "Poland": "Europe",
    "Portugal": "Europe",
    "Republic of Ireland": "Europe",
    "Romania": "Europe",
    "Russia": "Europe",
    "Scotland": "Europe",
    "Serbia": "Europe",
    "Serbia and Montenegro": "Europe",
    "Slovakia": "Europe",
    "Slovenia": "Europe",
    "Soviet Union": "Europe",
    "Spain": "Europe",
    "Sweden": "Europe",
    "Switzerland": "Europe",
    "Turkey": "Europe",
    "Ukraine": "Europe",
    "Wales": "Europe",
    "Yugoslavia": "Europe",
}


def get_continent(team_name: str) -> str:
    """Return the continent for a standardized team/country name.

    Args:
        team_name: Standardized team name (post name-mapping).

    Returns:
        Continent label, or ``"Unknown"`` if the team is not in the map.
    """
    return TEAM_CONTINENT_MAP.get(team_name, "Unknown")
