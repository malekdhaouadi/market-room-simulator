from datetime import datetime, timedelta, timezone

import yfinance as yf
from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.models import Actif, DonneeMarche
from app.models.enums import TypeActif

# Cache mémoire TTL pour les cotations (60 s)
_quote_cache: dict[str, tuple[float, datetime]] = {}
_QUOTE_TTL = timedelta(seconds=60)

DEFAULT_ASSETS: list[tuple[str, str, TypeActif]] = [
    ("AAPL", "Apple Inc.", TypeActif.ACTION),
    ("MSFT", "Microsoft Corp.", TypeActif.ACTION),
    ("TSLA", "Tesla Inc.", TypeActif.ACTION),
    ("MC.PA", "LVMH", TypeActif.ACTION),
    ("AIR.PA", "Airbus", TypeActif.ACTION),
    ("EURUSD=X", "EUR/USD", TypeActif.DEVISE),
    ("GBPUSD=X", "GBP/USD", TypeActif.DEVISE),
    ("GC=F", "Or (Gold futures)", TypeActif.MATIERE_PREMIERE),
    ("CL=F", "Pétrole brut (WTI)", TypeActif.MATIERE_PREMIERE),
    ("TLT", "iShares 20+ Year Treasury Bond ETF", TypeActif.OBLIGATION),
]

_PERIODS = {
    "1d": timedelta(days=1),
    "5d": timedelta(days=5),
    "1mo": timedelta(days=30),
    "3mo": timedelta(days=90),
    "6mo": timedelta(days=180),
    "1y": timedelta(days=365),
    "2y": timedelta(days=730),
    "5y": timedelta(days=1825),
    "max": timedelta(days=365 * 30),
}


def seed_default_assets(db: Session) -> int:
    """Insère les actifs par défaut si la table est vide."""
    if db.query(Actif).count() > 0:
        return 0
    for symbole, nom, typ in DEFAULT_ASSETS:
        db.add(Actif(symbole=symbole, nom=nom, type=typ))
    db.commit()
    return len(DEFAULT_ASSETS)


def list_assets(db: Session) -> list[Actif]:
    return db.query(Actif).order_by(Actif.symbole).all()


def get_asset(db: Session, symbole: str) -> Actif:
    actif = db.query(Actif).filter(Actif.symbole == symbole).first()
    if not actif:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Actif inconnu : {symbole}",
        )
    return actif


def get_quote(symbole: str) -> tuple[float, str]:
    """Retourne (prix, source). Sources : 'cache' (< 60 s), 'live', 'stale' (fallback)."""
    now = datetime.now(timezone.utc)
    cached = _quote_cache.get(symbole)
    if cached:
        price, ts = cached
        if now - ts < _QUOTE_TTL:
            return price, "cache"

    try:
        ticker = yf.Ticker(symbole)
        last = ticker.fast_info.last_price
        if last is None:
            raise ValueError("last_price indisponible")
        price = float(last)
        _quote_cache[symbole] = (price, now)
        return price, "live"
    except Exception as exc:
        if cached:
            price, _ = cached
            return price, "stale"
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Cotation indisponible pour {symbole} : {exc}",
        ) from exc


def get_history(db: Session, symbole: str, period: str = "1mo") -> list[DonneeMarche]:
    if period not in _PERIODS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Période invalide. Choix : {', '.join(_PERIODS.keys())}",
        )

    actif = get_asset(db, symbole)
    since = datetime.now(timezone.utc) - _PERIODS[period]

    oldest = (
        db.query(func.min(DonneeMarche.date))
        .filter(DonneeMarche.actif_id == actif.id)
        .scalar()
    )
    need_fetch = oldest is None or oldest.replace(tzinfo=timezone.utc) > since

    if need_fetch:
        _fetch_and_store(db, actif, period)

    rows = (
        db.query(DonneeMarche)
        .filter(DonneeMarche.date >= since, DonneeMarche.actif_id == actif.id)
        .order_by(DonneeMarche.date.asc())
        .all()
    )
    if not rows:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Aucune donnée de marché disponible pour {symbole}",
        )
    return rows


def _fetch_and_store(db: Session, actif: Actif, period: str) -> None:
    try:
        hist = yf.Ticker(actif.symbole).history(period=period)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Erreur lors de l'appel à yfinance : {exc}",
        ) from exc

    if hist is None or hist.empty:
        return

    rows = []
    for idx, row in hist.iterrows():
        rows.append({
            "actif_id": actif.id,
            "date": idx.to_pydatetime().replace(tzinfo=None),
            "ouverture": _safe_float(row["Open"]),
            "haut": _safe_float(row["High"]),
            "bas": _safe_float(row["Low"]),
            "cloture": _safe_float(row["Close"]),
            "volume": _safe_int(row["Volume"]),
        })

    if not rows:
        return

    stmt = (
        pg_insert(DonneeMarche)
        .values(rows)
        .on_conflict_do_nothing(index_elements=["actif_id", "date"])
    )
    db.execute(stmt)
    db.commit()


def _safe_float(value) -> float | None:
    try:
        f = float(value)
        return f if f == f else None  # NaN != NaN
    except (TypeError, ValueError):
        return None


def _safe_int(value) -> int:
    try:
        if value is None or value != value:
            return 0
        return int(value)
    except (TypeError, ValueError):
        return 0