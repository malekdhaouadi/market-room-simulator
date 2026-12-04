from datetime import date, datetime

from pydantic import BaseModel, Field


class PositionResponse(BaseModel):
    id: int
    actif_id: int
    symbole: str
    nom: str
    quantite: float
    prix_moyen: float
    prix_actuel: float
    valeur: float
    plus_value: float
    plus_value_pct: float
    stop_loss: float | None
    take_profit: float | None
    ouverte: bool
    date_ouverture: datetime
    date_fermeture: datetime | None
    prix_source: str  # "live", "cache", "stale", "prix_moyen" (fallback)


class PortfolioResponse(BaseModel):
    id: int
    capital_initial: float
    solde: float
    valeur_positions: float
    valeur_totale: float
    plus_value_totale: float
    performance_pct: float
    nombre_positions_ouvertes: int
    positions: list[PositionResponse]


class PortfolioHistoryPoint(BaseModel):
    date: date
    solde: float
    valeur_positions: float
    valeur_totale: float
    plus_value_totale: float
    performance_pct: float
    nombre_positions_ouvertes: int


class PortfolioHistoryResponse(BaseModel):
    period: str
    count: int
    points: list[PortfolioHistoryPoint]


class ProtectionUpdate(BaseModel):
    stop_loss: float | None = Field(None, gt=0)
    take_profit: float | None = Field(None, gt=0)