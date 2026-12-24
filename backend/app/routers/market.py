from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Utilisateur
from app.schemas.market import ActifResponse, HistoryResponse, QuoteResponse
from app.services import market as market_service

from app.schemas.market import (
    ActifResponse,
    HistoryResponse,
    IndicatorsResponse,
    QuoteResponse,
)

router = APIRouter()


@router.get("/assets", response_model=list[ActifResponse], summary="Liste des actifs disponibles")
def list_assets(
    db: Session = Depends(get_db),
    _: Utilisateur = Depends(get_current_user),
):
    return market_service.list_assets(db)


@router.get(
    "/assets/{symbole}/quote",
    response_model=QuoteResponse,
    summary="Dernière cotation (cache 60 s)",
)
def get_quote(
    symbole: str,
    _: Utilisateur = Depends(get_current_user),
):
    price, source = market_service.get_quote(symbole)
    devise = market_service.devise_de(symbole)
    try:
        taux = market_service.taux_vers_eur(devise)
    except HTTPException:
        taux = None
    return QuoteResponse(
        symbole=symbole,
        prix=price,
        source=source,
        timestamp=datetime.now(timezone.utc),
        devise=devise,
        taux_eur=taux,
    )


@router.get(
    "/assets/{symbole}/history",
    response_model=HistoryResponse,
    summary="Historique OHLCV (cache en base)",
)
def get_history(
    symbole: str,
    period: str = Query("1mo", description="1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, max"),
    db: Session = Depends(get_db),
    _: Utilisateur = Depends(get_current_user),
):
    candles = market_service.get_history(db, symbole, period)
    return HistoryResponse(
        symbole=symbole,
        period=period,
        count=len(candles),
        candles=candles,
    )


@router.get(
    "/assets/{symbole}/indicators",
    response_model=IndicatorsResponse,
    summary="Indicateurs techniques (MA20, MA50, RSI14, MACD, Bollinger)",
)
def get_indicators(
    symbole: str,
    period: str = Query("6mo", description="6mo, 1y, 2y, 5y, max"),
    db: Session = Depends(get_db),
    _: Utilisateur = Depends(get_current_user),
):
    return market_service.get_indicators(db, symbole, period)