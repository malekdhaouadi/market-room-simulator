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
    # Correction 4B : performance mesurée en validation glissante (5 périodes)
    accuracy_validation: float | None = None
    accuracy_naif: float | None = None
    auc_validation: float | None = None
    explications: list[ShapFeature]
    avertissement: str | None = None


class PredictionHistoryItem(BaseModel):
    id: int
    symbole: str
    direction: str
    confiance: float
    date: datetime

    model_config = {"from_attributes": True}


class GlobalFeatureImportance(BaseModel):
    variable: str
    importance_moyenne: float
    importance_pct: float


class GlobalImportanceResponse(BaseModel):
    symbole: str
    n_samples: int
    modele: str
    features: list[GlobalFeatureImportance]
    interpretation: str