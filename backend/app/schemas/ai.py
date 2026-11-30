from datetime import datetime

from pydantic import BaseModel


class ShapFeature(BaseModel):
    variable: str
    contribution: float
    valeur: float


class PredictionResponse(BaseModel):
    id: int
    symbole: str
    direction: str  # "HAUSSE" | "BAISSE"
    confiance: float
    prix_actuel: float
    modele: str
    date: datetime
    accuracy_train: float
    explications: list[ShapFeature]
    avertissement: str | None = None


class PredictionHistoryItem(BaseModel):
    id: int
    symbole: str
    direction: str
    confiance: float
    date: datetime

    model_config = {"from_attributes": True}