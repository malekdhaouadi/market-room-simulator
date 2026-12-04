from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Utilisateur
from app.schemas.portfolio import (
    PortfolioHistoryResponse,
    PortfolioResponse,
    PositionResponse,
    ProtectionUpdate,
)
from app.services import portfolio as portfolio_service
from app.services import orders as orders_service

router = APIRouter()


@router.get(
    "",
    response_model=PortfolioResponse,
    summary="Tableau de bord : solde, positions valorisées, performance",
)
def get_portfolio(
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    return portfolio_service.get_portfolio(db, current)


@router.get(
    "/history",
    response_model=PortfolioHistoryResponse,
    summary="Historique journalier de la valorisation du portefeuille",
)
def get_portfolio_history(
    period: str = Query(
        "1mo",
        description="Période minimale de marché : 1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, max",
    ),
    start_date: date | None = Query(
        None, description="Date de début incluse (YYYY-MM-DD)"
    ),
    end_date: date | None = Query(
        None, description="Date de fin incluse (YYYY-MM-DD)"
    ),
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    return portfolio_service.get_portfolio_history(
        db, current, period, start_date, end_date
    )


@router.get(
    "/positions",
    response_model=list[PositionResponse],
    summary="Liste des positions (ouvertes par défaut)",
)
def list_positions(
    include_closed: bool = Query(False, description="Inclure les positions fermées"),
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    return portfolio_service.list_positions(db, current, include_closed)


@router.patch(
    "/positions/{position_id}/protection",
    response_model=PositionResponse,
    summary="Mettre à jour le stop-loss et/ou take-profit",
)
def update_protection(
    position_id: int,
    payload: ProtectionUpdate,
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    return portfolio_service.update_protection(db, current, position_id, payload)


@router.post(
    "/check-protections",
    summary="Fermer les positions dont stop-loss ou take-profit est atteint",
)
def check_protections(
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    return orders_service.check_protections(db, current)