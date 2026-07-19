"""Display-layer (Portuguese) translations.

The processed data and ML pipeline always use the canonical English team
names from the source dataset (so future joins with external data sources
like FIFA/Elo rankings stay straightforward). This module only translates
labels for on-screen display in the Dash dashboard.
"""

from __future__ import annotations

TEAM_NAME_PT: dict[str, str] = {
    "Algeria": "Argélia",
    "Angola": "Angola",
    "Argentina": "Argentina",
    "Australia": "Austrália",
    "Austria": "Áustria",
    "Belgium": "Bélgica",
    "Bolivia": "Bolívia",
    "Bosnia and Herzegovina": "Bósnia e Herzegovina",
    "Brazil": "Brasil",
    "Bulgaria": "Bulgária",
    "Cameroon": "Camarões",
    "Canada": "Canadá",
    "Chile": "Chile",
    "China": "China",
    "Colombia": "Colômbia",
    "Costa Rica": "Costa Rica",
    "Cote d'Ivoire": "Costa do Marfim",
    "Croatia": "Croácia",
    "Cuba": "Cuba",
    "Czech Republic": "República Tcheca",
    "Czechoslovakia": "Tchecoslováquia",
    "Denmark": "Dinamarca",
    "Dutch East Indies": "Índias Orientais Holandesas",
    "East Germany": "Alemanha Oriental",
    "Ecuador": "Equador",
    "Egypt": "Egito",
    "El Salvador": "El Salvador",
    "England": "Inglaterra",
    "France": "França",
    "Germany": "Alemanha",
    "Ghana": "Gana",
    "Greece": "Grécia",
    "Haiti": "Haiti",
    "Honduras": "Honduras",
    "Hungary": "Hungria",
    "Iran": "Irã",
    "Iraq": "Iraque",
    "Israel": "Israel",
    "Italy": "Itália",
    "Jamaica": "Jamaica",
    "Japan": "Japão",
    "Kuwait": "Kuwait",
    "Mexico": "México",
    "Morocco": "Marrocos",
    "Netherlands": "Holanda",
    "New Zealand": "Nova Zelândia",
    "Nigeria": "Nigéria",
    "North Korea": "Coreia do Norte",
    "Northern Ireland": "Irlanda do Norte",
    "Norway": "Noruega",
    "Paraguay": "Paraguai",
    "Peru": "Peru",
    "Poland": "Polônia",
    "Portugal": "Portugal",
    "Republic of Ireland": "República da Irlanda",
    "Romania": "Romênia",
    "Russia": "Rússia",
    "Saudi Arabia": "Arábia Saudita",
    "Scotland": "Escócia",
    "Senegal": "Senegal",
    "Serbia": "Sérvia",
    "Serbia and Montenegro": "Sérvia e Montenegro",
    "Slovakia": "Eslováquia",
    "Slovenia": "Eslovênia",
    "South Africa": "África do Sul",
    "South Korea": "Coreia do Sul",
    "Soviet Union": "União Soviética",
    "Spain": "Espanha",
    "Sweden": "Suécia",
    "Switzerland": "Suíça",
    "Togo": "Togo",
    "Trinidad and Tobago": "Trinidad e Tobago",
    "Tunisia": "Tunísia",
    "Turkey": "Turquia",
    "Ukraine": "Ucrânia",
    "United Arab Emirates": "Emirados Árabes Unidos",
    "United States": "Estados Unidos",
    "Uruguay": "Uruguai",
    "Wales": "País de Gales",
    "Yugoslavia": "Iugoslávia",
    "Zaire": "Zaire",
}

CONTINENT_PT: dict[str, str] = {
    "Africa": "África",
    "Asia": "Ásia",
    "Europe": "Europa",
    "North America": "América do Norte",
    "South America": "América do Sul",
    "Oceania": "Oceania",
    "Unknown": "Desconhecido",
}

STAGE_PT: dict[str, str] = {
    "Group Stage": "Fase de Grupos",
    "Round of 16": "Oitavas de Final",
    "Quarter-finals": "Quartas de Final",
    "Semi-finals": "Semifinal",
    "Third Place Match": "Disputa de 3º Lugar",
    "Final": "Final",
}

RESULT_PT: dict[str, str] = {
    "Champion": "Campeão",
    "Runner-up": "Vice-campeão",
    "Third Place": "3º Lugar",
    "Fourth Place": "4º Lugar",
    "Eliminated": "Eliminado",
    "Home Win": "Vitória Mandante",
    "Away Win": "Vitória Visitante",
    "Draw": "Empate",
}


def translate_team(name: str) -> str:
    """Return the Portuguese display name for a team, or the original if unmapped."""
    return TEAM_NAME_PT.get(name, name)


def translate_continent(name: str) -> str:
    """Return the Portuguese display name for a continent, or the original if unmapped."""
    return CONTINENT_PT.get(name, name)


def translate_stage(name: str) -> str:
    """Return the Portuguese display name for a match stage, or the original if unmapped."""
    return STAGE_PT.get(name, name)


def translate_result(name: str) -> str:
    """Return the Portuguese display name for an official/match result, or the original."""
    return RESULT_PT.get(name, name)
