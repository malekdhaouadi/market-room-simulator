from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class OrderCreate(BaseModel):
    symbole: str = Field(..., min_length=1, max_length=20)
    sens: Literal["ACHAT", "VENTE"]
    quantite: float = Field(..., gt=0)
    type: Literal["MARCHE", "LIMITE"] = "MARCHE"
    prix_limite: float | None = Field(None, gt=0)
    confirm_risky: bool = False

    @field_validator("quantite")
    @classmethod
    def quantite_entiere(cls, v: float) -> float:
        # Point mineur C : pas de fractions d'actions (comme sur Euronext)
        if not float(v).is_integer():
            raise ValueError("La quantité doit être un nombre entier (pas de fraction d'action)")
        return v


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