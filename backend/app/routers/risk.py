from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Utilisateur
from app.schemas.risk import PortfolioRisk
from app.services import risk as risk_service

router = APIRouter()


@router.get(
    "/metrics",
    response_model=PortfolioRisk,
    summary="Métriques de risque du portefeuille (VaR, volatilité, Sharpe, drawdown)",
)
def get_metrics(
    lookback_days: int = Query(
        60, ge=20, le=365, description="Fenêtre historique en jours (20-365)"
    ),
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    return risk_service.compute_risk(db, current, lookback_days)