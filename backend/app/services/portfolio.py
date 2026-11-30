from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.models import Portefeuille, Position, Utilisateur
from app.schemas.portfolio import (
    PortfolioResponse,
    PositionResponse,
    ProtectionUpdate,
)
from app.services.market import get_quote


def _get_portefeuille(db: Session, user: Utilisateur) -> Portefeuille:
    portfolio = (
        db.query(Portefeuille)
        .filter(Portefeuille.utilisateur_id == user.id)
        .first()
    )
    if not portfolio:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Portefeuille introuvable",
        )
    return portfolio


def _current_price(symbole: str, fallback: float) -> tuple[float, str]:
    """Retourne (prix, source). En cas d'échec, utilise le prix moyen comme fallback."""
    try:
        price, source = get_quote(symbole)
        return price, source
    except HTTPException:
        return fallback, "prix_moyen"


def _build_position_response(pos: Position) -> PositionResponse:
    qty = float(pos.quantite)
    avg = float(pos.prix_moyen)
    price, source = _current_price(pos.actif.symbole, avg)

    valeur = qty * price
    plus_value = (price - avg) * qty
    plus_value_pct = ((price - avg) / avg * 100) if avg > 0 else 0.0

    return PositionResponse(
        id=pos.id,
        actif_id=pos.actif_id,
        symbole=pos.actif.symbole,
        nom=pos.actif.nom,
        quantite=qty,
        prix_moyen=avg,
        prix_actuel=price,
        valeur=round(valeur, 2),
        plus_value=round(plus_value, 2),
        plus_value_pct=round(plus_value_pct, 2),
        stop_loss=float(pos.stop_loss) if pos.stop_loss is not None else None,
        take_profit=float(pos.take_profit) if pos.take_profit is not None else None,
        ouverte=pos.ouverte,
        date_ouverture=pos.date_ouverture,
        date_fermeture=pos.date_fermeture,
        prix_source=source,
    )


def get_portfolio(db: Session, user: Utilisateur) -> PortfolioResponse:
    portfolio = _get_portefeuille(db, user)

    positions = (
        db.query(Position)
        .options(joinedload(Position.actif))
        .filter(
            Position.portefeuille_id == portfolio.id,
            Position.ouverte.is_(True),
        )
        .order_by(Position.date_ouverture.desc())
        .all()
    )

    position_responses = [_build_position_response(p) for p in positions]

    solde = float(portfolio.solde)
    capital_initial = float(portfolio.capital_initial)
    valeur_positions = sum(p.valeur for p in position_responses)
    valeur_totale = solde + valeur_positions
    plus_value_totale = valeur_totale - capital_initial
    performance_pct = (
        (plus_value_totale / capital_initial * 100) if capital_initial > 0 else 0.0
    )

    return PortfolioResponse(
        id=portfolio.id,
        capital_initial=capital_initial,
        solde=round(solde, 2),
        valeur_positions=round(valeur_positions, 2),
        valeur_totale=round(valeur_totale, 2),
        plus_value_totale=round(plus_value_totale, 2),
        performance_pct=round(performance_pct, 2),
        nombre_positions_ouvertes=len(position_responses),
        positions=position_responses,
    )


def list_positions(
    db: Session, user: Utilisateur, include_closed: bool = False
) -> list[PositionResponse]:
    portfolio = _get_portefeuille(db, user)
    query = (
        db.query(Position)
        .options(joinedload(Position.actif))
        .filter(Position.portefeuille_id == portfolio.id)
    )
    if not include_closed:
        query = query.filter(Position.ouverte.is_(True))
    positions = query.order_by(Position.date_ouverture.desc()).all()
    return [_build_position_response(p) for p in positions]


def update_protection(
    db: Session, user: Utilisateur, position_id: int, payload: ProtectionUpdate
) -> PositionResponse:
    portfolio = _get_portefeuille(db, user)
    position = (
        db.query(Position)
        .options(joinedload(Position.actif))
        .filter(
            Position.id == position_id,
            Position.portefeuille_id == portfolio.id,
        )
        .first()
    )
    if not position:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Position {position_id} introuvable",
        )
    if not position.ouverte:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Impossible de modifier la protection d'une position fermée",
        )

    if payload.stop_loss is not None:
        position.stop_loss = Decimal(str(payload.stop_loss))
    if payload.take_profit is not None:
        position.take_profit = Decimal(str(payload.take_profit))

    db.commit()
    db.refresh(position)
    return _build_position_response(position)