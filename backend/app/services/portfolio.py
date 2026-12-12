from collections import defaultdict
from datetime import date, datetime, timezone
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.models import (
    ApportCapital,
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


# =====================================================================
# Helpers — capital de référence (gamification)
# =====================================================================

def _total_apports(db: Session, user_id: int) -> float:
    """Somme cumulée de tous les déblocages de capital (bonus, quiz, parcours)."""
    total = (
        db.query(func.coalesce(func.sum(ApportCapital.montant), 0))
        .filter(ApportCapital.utilisateur_id == user_id)
        .scalar()
    )
    return float(total)


def _capital_base(db: Session, user: Utilisateur, portfolio: Portefeuille) -> float:
    """Capital de référence = capital_initial + Σ apports.

    Utilisé pour calculer la performance réelle, indépendamment des bonus reçus.
    """
    return float(portfolio.capital_initial) + _total_apports(db, user.id)


# =====================================================================
# Helpers — portefeuille et prix
# =====================================================================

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
    """Retourne (prix, source). Fallback sur prix_moyen si yfinance échoue."""
    try:
        price, source = get_quote(symbole)
        return price, source
    except HTTPException:
        return fallback, "prix_moyen"


def _taux_eur(symbole: str) -> tuple[float, bool]:
    """(unités de devise pour 1 EUR, disponible). Correction 1A."""
    devise = market_service.devise_de(symbole)
    try:
        return float(market_service.taux_vers_eur(devise)), True
    except HTTPException:
        return 1.0, devise == "EUR"


def _build_position_response(pos: Position) -> PositionResponse:
    qty = float(pos.quantite)
    avg = float(pos.prix_moyen)               # devise de cotation
    price, source = _current_price(pos.actif.symbole, avg)
    taux, taux_ok = _taux_eur(pos.actif.symbole)
    if not taux_ok:
        source = "taux_de_change_indisponible"

    # Prix affichés dans la devise de cotation, montants convertis en euros
    valeur = qty * price / taux
    plus_value = (price - avg) * qty / taux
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


def _fx_du_jour(fx: dict | None, day: date) -> Decimal:
    """Taux EUR/devise du jour (dernier connu à cette date), 1 pour l'euro."""
    if not fx:
        return Decimal("1")
    taux = None
    for d, t in fx["hist"]:
        if d > day:
            break
        taux = t
    return Decimal(str(taux if taux is not None else fx["live"]))


# =====================================================================
# Snapshot actuel
# =====================================================================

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

    capital_base = _capital_base(db, user, portfolio)
    plus_value_totale = valeur_totale - capital_base
    performance_pct = (
        (plus_value_totale / capital_base * 100) if capital_base > 0 else 0.0
    )

    return PortfolioResponse(
        id=portfolio.id,
        capital_initial=capital_initial,
        capital_base=round(capital_base, 2),  # ← FIX #1
        solde=round(solde, 2),
        valeur_positions=round(valeur_positions, 2),
        valeur_totale=round(valeur_totale, 2),
        plus_value_totale=round(plus_value_totale, 2),
        performance_pct=round(performance_pct, 2),
        nombre_positions_ouvertes=len(position_responses),
        positions=position_responses,
    )


# =====================================================================
# Historique reconstitué (transactions + apports + prix)
# =====================================================================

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

    # Vérifie que la fonction helper existe (sinon AttributeError plus loin)
    if not hasattr(market_service, "period_for_start_date"):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="market_service.period_for_start_date manquant — voir fix dans market.py",
        )

    fetch_period = market_service.period_for_start_date(start_date, period, end)
    portfolio = _get_portefeuille(db, user)

    # ---------- Chargement des transactions ----------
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

    # ---------- Chargement des apports (FIX #3) ----------
    apports = (
        db.query(ApportCapital)
        .filter(ApportCapital.utilisateur_id == user.id)
        .order_by(ApportCapital.date.asc(), ApportCapital.id.asc())
        .all()
    )

    # ---------- Chargement des prix ----------
    symbols = sorted({
        tx.ordre.actif.symbole
        for tx in transactions
        if _as_date(tx.date) <= end
    })

    prices_by_symbol: dict[str, list[tuple[date, Decimal]]] = {}
    market_dates: set[date] = set()
    fx_by_symbol: dict[str, dict] = {}
    for symbol in symbols:
        devise = market_service.devise_de(symbol)
        if devise != "EUR":
            fx_by_symbol[symbol] = {
                "hist": sorted(market_service.fx_history(db, devise, fetch_period).items()),
                "live": _taux_eur(symbol)[0],
            }
        candles = market_service.get_history(db, symbol, fetch_period)
        prices: list[tuple[date, Decimal]] = []
        for candle in candles:
            candle_date = _as_date(candle.date)
            if candle_date.weekday() >= 5 or candle.cloture is None:
                continue
            if start_date and candle_date < start_date:
                continue
            if candle_date > end:
                continue
            prices.append((candle_date, Decimal(str(candle.cloture))))
            market_dates.add(candle_date)
        prices.sort(key=lambda item: item[0])
        prices_by_symbol[symbol] = prices

    # ---------- Rejeu chronologique ----------
    capital_initial_dec = Decimal(str(portfolio.capital_initial))
    cash = capital_initial_dec
    quantities: dict[str, Decimal] = defaultdict(Decimal)
    last_prices: dict[str, Decimal] = {}
    price_indexes = dict.fromkeys(prices_by_symbol, 0)

    points: list[PortfolioHistoryPoint] = []
    transaction_index = 0
    apport_index = 0
    cumulative_apports = Decimal("0")

    for day in sorted(market_dates):
        # Applique les transactions survenues jusqu'à ce jour
        while transaction_index < len(transactions):
            tx = transactions[transaction_index]
            if _as_date(tx.date) > day:
                break
            order = tx.ordre
            symbol = order.actif.symbole
            qty = Decimal(str(tx.quantite))
            price = Decimal(str(tx.prix_execution))
            fees = Decimal(str(tx.frais or 0))
            taux_tx = Decimal(str(tx.taux_change or 1))
            if order.sens == SensOrdre.ACHAT:
                quantities[symbol] += qty
                cash -= price * qty / taux_tx + fees
            else:
                quantities[symbol] -= qty
                cash += price * qty / taux_tx - fees
            transaction_index += 1

        # Applique les apports survenus jusqu'à ce jour (FIX #3)
        while apport_index < len(apports):
            apport = apports[apport_index]
            if _as_date(apport.date) > day:
                break
            montant = Decimal(str(apport.montant))
            cash += montant
            cumulative_apports += montant
            apport_index += 1

        # Met à jour les prix connus
        for symbol, prices in prices_by_symbol.items():
            idx = price_indexes[symbol]
            while idx < len(prices) and prices[idx][0] <= day:
                last_prices[symbol] = prices[idx][1]
                idx += 1
            price_indexes[symbol] = idx

        active_symbols = [
            s for s, q in quantities.items() if q > 0
        ]
        if any(s not in last_prices for s in active_symbols):
            continue

        value_positions = sum(
            (
                quantities[s] * last_prices[s] / _fx_du_jour(fx_by_symbol.get(s), day)
                for s in active_symbols
            ),
            Decimal("0"),
        )
        capital_base_at_day = capital_initial_dec + cumulative_apports
        points.append(
            _history_point(
                day=day,
                cash=cash,
                value_positions=value_positions,
                capital_base=capital_base_at_day,  # ← FIX #4
                open_positions=len(active_symbols),
            )
        )

    # ---------- Point live (aujourd'hui) ----------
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
        points = [p for p in points if p.date != today]
        points.append(live_point)
        points.sort(key=lambda p: p.date)

    return PortfolioHistoryResponse(
        capital_initial=float(portfolio.capital_initial),  # ← FIX #2
        period=period,
        count=len(points),
        points=points,
    )


def _history_point(
    day: date,
    cash: Decimal,
    value_positions: Decimal,
    capital_base: Decimal,
    open_positions: int,
) -> PortfolioHistoryPoint:
    total = cash + value_positions
    gain = total - capital_base
    performance = (gain / capital_base * 100) if capital_base > 0 else Decimal("0")
    return PortfolioHistoryPoint(
        date=day,
        solde=round(float(cash), 2),
        valeur_positions=round(float(value_positions), 2),
        valeur_totale=round(float(total), 2),
        plus_value_totale=round(float(gain), 2),
        performance_pct=round(float(performance), 2),
        nombre_positions_ouvertes=open_positions,
    )


def _as_date(value) -> date:
    """Normalise datetime|date → date (FIX #7)."""
    if isinstance(value, datetime):
        return value.date()
    return value


# =====================================================================
# Positions et protections
# =====================================================================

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