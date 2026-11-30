from datetime import datetime

from pydantic import BaseModel, EmailStr


class AdminUserResponse(BaseModel):
    id: int
    nom: str
    email: EmailStr
    role: str
    niveau: str
    actif: bool
    date_creation: datetime
    solde: float | None = None
    nombre_ordres: int = 0
    nombre_positions: int = 0

    model_config = {"from_attributes": True}


class RoleUpdate(BaseModel):
    role: str  # "UTILISATEUR" | "ADMINISTRATEUR"


class StatusUpdate(BaseModel):
    actif: bool


class StatsResponse(BaseModel):
    utilisateurs_total: int
    utilisateurs_actifs: int
    administrateurs: int
    ordres_total: int
    ordres_executes: int
    ordres_rejetes: int
    ordres_en_attente: int
    positions_ouvertes: int
    transactions_total: int
    predictions_total: int
    stress_runs_total: int
    volume_echange_total: float
    capital_initial_total: float
    valeur_portefeuilles_total: float


class ActivityItem(BaseModel):
    id: int
    utilisateur_id: int | None
    utilisateur_email: str | None
    action: str
    details: str | None
    date: datetime