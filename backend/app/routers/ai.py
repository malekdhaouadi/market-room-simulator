from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Utilisateur
from app.schemas.ai import PredictionHistoryItem, PredictionResponse
from app.services import ai as ai_service

from app.schemas.ai import (
    GlobalImportanceResponse,
    PredictionHistoryItem,
    PredictionResponse,
)

router = APIRouter()


@router.get(
    "/predict/{symbole}",
    response_model=PredictionResponse,
    summary="Prédiction de tendance + explication SHAP",
)
def predict(
    symbole: str,
    retrain: bool = Query(False, description="Forcer le réentraînement du modèle"),
    db: Session = Depends(get_db),
    _: Utilisateur = Depends(get_current_user),
):
    return ai_service.predict(db, symbole, force_retrain=retrain)


@router.get(
    "/history/{symbole}",
    response_model=list[PredictionHistoryItem],
    summary="Historique des prédictions pour un actif",
)
def history(
    symbole: str,
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    _: Utilisateur = Depends(get_current_user),
):
    rows = ai_service.get_history(db, symbole, limit)
    return [
        PredictionHistoryItem(
            id=r.id,
            symbole=symbole,
            direction=r.direction,
            confiance=float(r.confiance),
            date=r.date,
        )
        for r in rows
    ]


@router.post(
    "/cache/invalidate",
    summary="Vider le cache des modèles (utile pour la démo)",
)
def invalidate(
    symbole: str | None = Query(None),
    _: Utilisateur = Depends(get_current_user),
):
    n = ai_service.invalidate_cache(symbole)
    return {"invalidated": n, "symbole": symbole}


@router.get(
    "/global-importance/{symbole}",
    response_model=GlobalImportanceResponse,
    summary="Importance globale des features (moyenne des |SHAP|)",
)
def global_importance(
    symbole: str,
    n_samples: int = Query(100, ge=10, le=500),
    db: Session = Depends(get_db),
    _: Utilisateur = Depends(get_current_user),
):
    return ai_service.global_importance(db, symbole, n_samples)