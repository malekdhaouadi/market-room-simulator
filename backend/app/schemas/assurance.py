from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class AssureCreate(BaseModel):
    nom: str = Field(..., min_length=2, max_length=120)
    age: int = Field(..., ge=18, le=100)
    sexe: Literal["M", "F"]
    profession_risque: bool = False
    situation_familiale: Literal["CELIBATAIRE", "MARIE", "DIVORCE", "VEUF"] = "CELIBATAIRE"
    revenu_annuel: float = Field(..., ge=0)


class AssureResponse(BaseModel):
    id: int
    nom: str
    age: int
    sexe: str
    profession_risque: bool
    situation_familiale: str
    revenu_annuel: float
    date_creation: datetime

    model_config = {"from_attributes": True}


class ContratCreate(BaseModel):
    assure_id: int
    type_assurance: Literal["AUTO", "HABITATION", "VIE", "SANTE"]
    duree_mois: int = Field(12, ge=1, le=120)
    garanties: str | None = None
    franchise: float = Field(0, ge=0, le=10000)
    # Auto (freMTPL2) : valeurs médianes du portefeuille si absentes
    bonus_malus: int | None = Field(None, ge=50, le=150)
    puissance_vehicule: int | None = Field(None, ge=4, le=12)
    age_vehicule: int | None = Field(None, ge=0, le=20)
    carburant: Literal["Diesel", "Regular"] | None = None
    zone: Literal["A", "B", "C", "D", "E", "F"] | None = None
    region: str | None = Field(None, pattern=r"^R\d{2}$")
    # Habitation (France Assureurs)
    type_logement: Literal["MAISON", "APPARTEMENT"] | None = None
    # Vie (temporaire décès) : obligatoire pour un contrat vie
    capital_deces: float | None = Field(None, gt=0, le=5_000_000)


class ShapFeature(BaseModel):
    variable: str
    contribution: float
    valeur: float | str


class ContratResponse(BaseModel):
    id: int
    assure_id: int
    assure_nom: str
    type_assurance: str
    duree_mois: int
    garanties: str | None
    franchise: float
    prime_annuelle: float
    date_debut: datetime
    actif: bool

    # Détails de la prédiction au moment de la création
    probabilite_sinistre: float
    severite_estimee: float
    prime_pure: float
    marge_estimee: float
    modele: str
    explications: list[ShapFeature] = []
    avertissement: str | None = None


class SinistreCreate(BaseModel):
    type_sinistre: str = Field(..., min_length=1, max_length=80)
    montant: float = Field(..., gt=0)
    description: str | None = None


class SinistreResponse(BaseModel):
    id: int
    contrat_id: int
    type_sinistre: str
    montant: float
    description: str | None
    statut: str
    date_survenance: datetime

    model_config = {"from_attributes": True}


class RentabiliteResponse(BaseModel):
    contrat_id: int
    prime_annuelle: float
    prime_pure: float
    marge_estimee: float
    sinistres_total_declares: float
    sinistres_total_payes: float
    nb_sinistres: int
    ratio_sinistralite: float
    profit_estime: float
    interpretation: str


class StatsAssuranceResponse(BaseModel):
    nb_assures: int
    nb_contrats: int
    primes_collectees_total: float
    sinistres_declares_total: float
    sinistres_payes_total: float
    ratio_sinistralite_global: float
    marge_estimee_totale: float
    repartition_par_type: list[dict]

class SimulerRequest(BaseModel):
    age: int = Field(..., ge=18, le=100)
    # Champs conservés pour compatibilité : n'entrent dans aucun tarif
    # (le sexe est interdit en tarification dans l'UE depuis le 21/12/2012).
    sexe: Literal["M", "F"] | None = None
    profession_risque: bool = False
    situation_familiale: Literal["CELIBATAIRE", "MARIE", "DIVORCE", "VEUF"] | None = None
    revenu_annuel: float | None = Field(None, ge=0)
    type_assurance: Literal["AUTO", "HABITATION", "VIE", "SANTE"]
    duree_mois: int = Field(12, ge=1, le=120)
    franchise: float = Field(0, ge=0, le=10000)
    # Auto (freMTPL2) : valeurs médianes du portefeuille si absentes
    bonus_malus: int | None = Field(None, ge=50, le=150)
    puissance_vehicule: int | None = Field(None, ge=4, le=12)
    age_vehicule: int | None = Field(None, ge=0, le=20)
    carburant: Literal["Diesel", "Regular"] | None = None
    zone: Literal["A", "B", "C", "D", "E", "F"] | None = None
    region: str | None = Field(None, pattern=r"^R\d{2}$")
    # Habitation (France Assureurs)
    type_logement: Literal["MAISON", "APPARTEMENT"] | None = None
    # Vie (temporaire décès) : obligatoire pour un contrat vie
    capital_deces: float | None = Field(None, gt=0, le=5_000_000)


class SimulerResponse(BaseModel):
    type_assurance: str
    modele: str | None = None
    probabilite_sinistre: float
    severite_estimee: float
    prime_pure: float
    prime_commerciale: float
    marge_estimee: float
    explications: list[ShapFeature]
    avertissement: str

class StatutSinistreUpdate(BaseModel):
    statut: Literal["DECLARE", "EN_COURS", "INDEMNISE", "REJETE"]


class ProvisionnementItem(BaseModel):
    type_assurance: str
    nb_contrats_actifs: int
    prime_pure_totale: float
    sinistres_declares_non_payes: float
    provision_totale: float


class ProvisionnementResponse(BaseModel):
    nb_contrats_actifs: int
    prime_pure_totale: float
    sinistres_declares_non_payes: float
    provision_totale: float
    par_type: list[ProvisionnementItem]
    avertissement: str