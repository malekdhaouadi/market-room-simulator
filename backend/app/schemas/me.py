from datetime import datetime

from pydantic import BaseModel


class MeDeleteRequest(BaseModel):
    mot_de_passe: str


class MeExportResponse(BaseModel):
    exported_at: datetime
    utilisateur: dict
    portefeuille: dict | None = None
    ordres: list[dict] = []
    positions: list[dict] = []
    transactions: list[dict] = []
    predictions: list[dict] = []
    resultats_stress: list[dict] = []
    assures: list[dict] = []
    contrats_assurance: list[dict] = []
    sinistres: list[dict] = []
    journal: list[dict] = []