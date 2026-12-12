from datetime import datetime

from pydantic import BaseModel


class BankResponse(BaseModel):
    id: int
    nom: str
    type: str
    total_actifs: float
    ratio_solvabilite: float
    taux_npl: float
    rentabilite: float | None
    ratio_liquidite: float

    model_config = {"from_attributes": True}


class ScenarioResponse(BaseModel):
    id: int
    nom: str
    description: str | None
    variation_pib: float | None = None
    variation_taux: float | None
    variation_chomage: float | None
    variation_defaut: float | None
    variation_marche: float | None

    model_config = {"from_attributes": True}


class ShapFeature(BaseModel):
    variable: str
    contribution: float


class StressResultResponse(BaseModel):
    id: int
    banque: BankResponse
    scenario: ScenarioResponse

    ratio_avant: float
    ratio_apres: float
    npl_avant: float
    npl_apres: float
    rentabilite_avant: float | None
    rentabilite_apres: float | None
    liquidite_avant: float
    liquidite_apres: float

    pertes_estimees: float
    variation_solvabilite_pp: float
    variation_npl_pp: float

    modele: str
    date: datetime
    explications: list[ShapFeature]
    avertissement: str


class ComparisonResponse(BaseModel):
    scenario: ScenarioResponse
    banque_a: StressResultResponse
    banque_b: StressResultResponse
    conclusion: str


class RunRequest(BaseModel):
    banque_id: int
    scenario_id: int