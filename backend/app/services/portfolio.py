from collections import defaultdict
from datetime import date, datetime, timezone
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.models import (
    Ordre,
    Portefeuille,
    Position,
    TransactionOrdre,
    Utilisateur,
)
from app.models.enums import SensOrdre, StatutOrdre
from app.schemas.portfolio import (
    PortfolioHistoryPoint,
    PortfolioHistoryResponse,
    PortfolioResponse,
    PositionResponse,
    ProtectionUpdate,
)
from app.services import market as market_service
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


def get_portfolio_history(
    db: Session,
    user: Utilisateur,
    period: str = "1mo",
    start_date: date | None = None,
    end_date: date | None = None,
) -> PortfolioHistoryResponse:
    today = datetime.now(timezone.utc).date()
    end = end_date or today
    if start_date and start_date > end:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="start_date doit être antérieure ou égale à end_date",
        )
    if end > today:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="end_date ne peut pas être dans le futur",
        )

    fetch_period = market_service.period_for_start_date(start_date, period, end)
    portfolio = _get_portefeuille(db, user)
    transactions = (
        db.query(TransactionOrdre)
        .join(TransactionOrdre.ordre)
        .options(joinedload(TransactionOrdre.ordre).joinedload(Ordre.actif))
        .filter(
            Ordre.portefeuille_id == portfolio.id,
            Ordre.statut == StatutOrdre.EXECUTE,
        )
        .order_by(TransactionOrdre.date.asc(), TransactionOrdre.id.asc())
        .all()
    )

    symbols = sorted(
        {
            tx.ordre.actif.symbole
            for tx in transactions
            if (tx.date.date() if isinstance(tx.date, datetime) else tx.date) <= end
        }
    )
    prices_by_symbol: dict[str, list[tuple[date, Decimal]]] = {}
    market_dates: set[date] = set()
    for symbol in symbols:
        candles = market_service.get_history(db, symbol, fetch_period)
        prices = []
        for candle in candles:
            candle_date = (
                candle.date.date()
                if isinstance(candle.date, datetime)
                else candle.date
            )
            if candle_date.weekday() >= 5 or candle.cloture is None:
                continue
            close = Decimal(str(candle.cloture))
            if start_date and candle_date < start_date:
                continue
            if candle_date > end:
                continue
            prices.append((candle_date, close))
            market_dates.add(candle_date)
        prices.sort(key=lambda item: item[0])
        prices_by_symbol[symbol] = prices

    cash = Decimal(str(portfolio.capital_initial))
    quantities: dict[str, Decimal] = defaultdict(Decimal)
    last_prices: dict[str, Decimal] = {}
    price_indexes = dict.fromkeys(prices_by_symbol, 0)
    points: list[PortfolioHistoryPoint] = []
    transaction_index = 0

    for day in sorted(market_dates):
        while transaction_index < len(transactions):
            tx = transactions[transaction_index]
            tx_date = tx.date.date() if isinstance(tx.date, datetime) else tx.date
            if tx_date > day:
                break
            order = tx.ordre
            symbol = order.actif.symbole
            quantity = Decimal(str(tx.quantite))
            execution_price = Decimal(str(tx.prix_execution))
            fees = Decimal(str(tx.frais or 0))
            if order.sens == SensOrdre.ACHAT:
                quantities[symbol] += quantity
                cash -= execution_price * quantity + fees
            else:
                quantities[symbol] -= quantity
                cash += execution_price * quantity - fees
            transaction_index += 1

        for symbol, prices in prices_by_symbol.items():
            price_index = price_indexes[symbol]
            while price_index < len(prices) and prices[price_index][0] <= day:
                last_prices[symbol] = prices[price_index][1]
                price_index += 1
            price_indexes[symbol] = price_index

        active_symbols = [
            symbol for symbol, quantity in quantities.items() if quantity > 0
        ]
        if any(symbol not in last_prices for symbol in active_symbols):
            continue

        value_positions = sum(
            (quantities[symbol] * last_prices[symbol] for symbol in active_symbols),
            Decimal("0"),
        )
        points.append(
            _history_point(
                day,
                cash,
                value_positions,
                Decimal(str(portfolio.capital_initial)),
                len(active_symbols),
            )
        )

    # The current point uses the exact same quote/fallback calculation as GET /portfolio.
    # It is a live snapshot, not a fabricated historical close.
    if end == today and today.weekday() < 5 and (not start_date or start_date <= today):
        snapshot = get_portfolio(db, user)
        live_point = PortfolioHistoryPoint(
            date=today,
            solde=snapshot.solde,
            valeur_positions=snapshot.valeur_positions,
            valeur_totale=snapshot.valeur_totale,
            plus_value_totale=snapshot.plus_value_totale,
            performance_pct=snapshot.performance_pct,
            nombre_positions_ouvertes=snapshot.nombre_positions_ouvertes,
        )
        points = [point for point in points if point.date != today]
        points.append(live_point)
        points.sort(key=lambda point: point.date)

    return PortfolioHistoryResponse(
        period=period,
        count=len(points),
        points=points,
    )


def _history_point(
    day: date,
    cash: Decimal,
    value_positions: Decimal,
    initial_capital: Decimal,
    open_positions: int,
) -> PortfolioHistoryPoint:
    total = cash + value_positions
    gain = total - initial_capital
    performance = gain / initial_capital * 100 if initial_capital > 0 else Decimal("0")
    return PortfolioHistoryPoint(
        date=day,
        solde=round(float(cash), 2),
        valeur_positions=round(float(value_positions), 2),
        valeur_totale=round(float(total), 2),
        plus_value_totale=round(float(gain), 2),
        performance_pct=round(float(performance), 2),
        nombre_positions_ouvertes=open_positions,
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