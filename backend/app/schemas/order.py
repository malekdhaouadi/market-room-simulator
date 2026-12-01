from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class OrderCreate(BaseModel):
    symbole: str = Field(..., min_length=1, max_length=20)
    sens: Literal["ACHAT", "VENTE"]
    quantite: float = Field(..., gt=0)
    type: Literal["MARCHE", "LIMITE"] = "MARCHE"
    prix_limite: float | None = Field(None, gt=0)
    confirm_risky: bool = False


class OrderResponse(BaseModel):
    id: int
    actif_id: int
    symbole: str
    sens: str
    type: str
    quantite: float
    prix_limite: float | None
    statut: str
    date_creation: datetime
    prix_execution: float | None = None
    frais: float | None = None
    risk_warning: str | None = None