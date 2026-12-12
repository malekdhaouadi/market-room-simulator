from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo
import numpy as np
import pandas as pd
import yfinance as yf
from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.models import Actif, DonneeMarche
from app.models.enums import TypeActif

# Cache mémoire TTL pour les cotations (60 s)
_quote_cache: dict[str, tuple[float, datetime]] = {}
_QUOTE_TTL = timedelta(seconds=60)

DEFAULT_ASSETS: list[tuple[str, str, TypeActif]] = [
    # --- Indices ---
    ("^FCHI",    "CAC 40",                        TypeActif.INDICE),
    ("^STOXX50E","Euro Stoxx 50",                 TypeActif.INDICE),
    ("^GDAXI",   "DAX 40",                        TypeActif.INDICE),
    ("^FTSE",    "FTSE 100",                      TypeActif.INDICE),

    # --- Actions françaises (CAC 40) ---
    ("MC.PA",    "LVMH",                          TypeActif.ACTION),
    ("RMS.PA",   "Hermès",                        TypeActif.ACTION),
    ("TTE.PA",   "TotalEnergies",                 TypeActif.ACTION),
    ("OR.PA",    "L'Oréal",                       TypeActif.ACTION),
    ("SAN.PA",   "Sanofi",                        TypeActif.ACTION),
    ("AIR.PA",   "Airbus",                        TypeActif.ACTION),
    ("BNP.PA",   "BNP Paribas",                   TypeActif.ACTION),
    ("ACA.PA",   "Crédit Agricole",               TypeActif.ACTION),
    ("GLE.PA",   "Société Générale",              TypeActif.ACTION),
    ("CS.PA",    "AXA",                           TypeActif.ACTION),

    # --- Actions US (comparaison) ---
    ("AAPL",     "Apple Inc.",                    TypeActif.ACTION),
    ("MSFT",     "Microsoft Corp.",               TypeActif.ACTION),

    # --- Devises (focus euro) ---
    ("EURUSD=X", "EUR/USD",                       TypeActif.DEVISE),
    ("EURGBP=X", "EUR/GBP",                       TypeActif.DEVISE),
    ("EURJPY=X", "EUR/JPY",                       TypeActif.DEVISE),

    # --- Matières premières ---
    ("GC=F",     "Or (Gold futures)",             TypeActif.MATIERE_PREMIERE),
    ("BZ=F",     "Pétrole Brent",                 TypeActif.MATIERE_PREMIERE),
    ("CL=F",     "Pétrole WTI",                   TypeActif.MATIERE_PREMIERE),

    # --- Obligations ---
    ("IBGL.AS",  "iShares Euro Govt Bond",        TypeActif.OBLIGATION),
    ("TLT",      "iShares 20+ Y Treasury",        TypeActif.OBLIGATION),

    # --- ETF ---
    ("EWQ",      "iShares MSCI France",           TypeActif.ACTION),
]

# ----------------------------------------------------------------------
# Devises (correction 1A) : le solde est en euros, certains actifs cotent en
# dollars ou en livres. Les montants sont convertis au cours du jour.
# Les indices et les paires de devises sont consultables mais non négociables.
# ----------------------------------------------------------------------
DEVISE_ACTIF: dict[str, str] = {
    "AAPL": "USD", "MSFT": "USD", "TLT": "USD", "EWQ": "USD",
    "GC=F": "USD", "BZ=F": "USD", "CL=F": "USD",
    "^FTSE": "GBP",
}
PAIRE_EUR = {"USD": "EURUSD=X", "GBP": "EURGBP=X"}  # unités de devise pour 1 EUR
TYPES_NON_NEGOCIABLES = {TypeActif.INDICE, TypeActif.DEVISE}


def devise_de(symbole: str) -> str:
    return DEVISE_ACTIF.get(symbole, "EUR")


def taux_vers_eur(devise: str) -> float:
    """Nombre d'unités de `devise` pour 1 EUR (1.0 pour l'euro). Montant EUR = montant / taux."""
    if devise == "EUR":
        return 1.0
    taux, _ = get_quote(PAIRE_EUR[devise])
    return float(taux)


def fx_history(db: Session, devise: str, period: str) -> dict:
    """Historique {date: taux} de la paire EUR/devise ; {} si euro ou indisponible."""
    if devise == "EUR":
        return {}
    try:
        candles = get_history(db, PAIRE_EUR[devise], period)
    except HTTPException:
        return {}
    out = {}
    for c in candles:
        if c.cloture is None:
            continue
        d = c.date.date() if isinstance(c.date, datetime) else c.date
        out[d] = float(c.cloture)
    return out


def est_negociable(actif: Actif) -> bool:
    return actif.type not in TYPES_NON_NEGOCIABLES


# ----------------------------------------------------------------------
# Horaires de cotation (point mineur C) : hors séance, un ordre au marché est
# mis en attente et exécuté à la réouverture. Jours fériés non gérés.
# ----------------------------------------------------------------------
_NY = ZoneInfo("America/New_York")
SEANCES = {
    "EURONEXT": (ZoneInfo("Europe/Paris"), time(9, 0), time(17, 30)),
    "NYSE": (_NY, time(9, 30), time(16, 0)),
}


def place_de_cotation(symbole: str) -> str:
    if symbole.endswith((".PA", ".AS")):
        return "EURONEXT"
    if symbole.endswith("=F"):
        return "CME"          # contrats à terme : quasi 24 h / 24 en semaine
    return "NYSE"


def marche_ouvert(symbole: str, maintenant: datetime | None = None) -> bool:
    now = maintenant or datetime.now(timezone.utc)
    place = place_de_cotation(symbole)
    if place == "CME":
        et = now.astimezone(_NY)
        jour, t = et.weekday(), et.time()
        if jour == 5:                       # samedi
            return False
        if jour == 6:                       # dimanche : ouverture à 18 h (New York)
            return t >= time(18, 0)
        if jour == 4 and t >= time(17, 0):  # vendredi : clôture à 17 h
            return False
        return not (time(17, 0) <= t < time(18, 0))   # pause quotidienne
    tz, ouverture, cloture = SEANCES[place]
    local = now.astimezone(tz)
    return local.weekday() < 5 and ouverture <= local.time() < cloture


# Référence à la vraie fonction (les tests remplacent marche_ouvert pour rester indépendants de l'heure)
_marche_ouvert_reel = marche_ouvert

HORAIRES_TEXTE = {
    "EURONEXT": "Euronext : du lundi au vendredi, 9 h - 17 h 30 (heure de Paris)",
    "NYSE": "New York : du lundi au vendredi, 15 h 30 - 22 h (heure de Paris)",
    "CME": "Contrats à terme : du dimanche soir au vendredi soir, pause quotidienne d'une heure",
}


# Rafraîchissement de l'historique (correction 2) : au plus une mise à jour
# par symbole toutes les 15 minutes.
_REFRESH_TTL = timedelta(minutes=15)
_last_refresh: dict[str, datetime] = {}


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


def period_for_start_date(
    start_date: date | None, period: str, end_date: date | None = None
) -> str:
    """Choose a supported market period covering the requested inclusive date range."""
    if period not in _PERIODS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Période invalide. Choix : {', '.join(_PERIODS.keys())}",
        )
    if start_date is None and end_date is not None:
        start_date = end_date - _PERIODS[period] + timedelta(days=1)
    if start_date is None:
        return period

    required = max(
        _PERIODS[period],
        datetime.now(timezone.utc).date() - start_date + timedelta(days=1),
    )
    if required > _PERIODS["max"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La période demandée ne peut pas dépasser 30 ans",
        )
    return next(
        (name for name, duration in _PERIODS.items() if duration >= required),
        "max",
    )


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
    else:
        _refresh_recent(db, actif)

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


def _refresh_recent(db: Session, actif: Actif) -> None:
    """Ajoute les jours manquants depuis le dernier cours enregistré (correction 2)."""
    now = datetime.now(timezone.utc)
    last = _last_refresh.get(actif.symbole)
    if last and now - last < _REFRESH_TTL:
        return
    newest = (
        db.query(func.max(DonneeMarche.date))
        .filter(DonneeMarche.actif_id == actif.id)
        .scalar()
    )
    if newest is None:
        return
    ecart = now - newest.replace(tzinfo=timezone.utc)
    if ecart < timedelta(hours=20):
        return
    period = next(
        (name for name, duree in _PERIODS.items() if duree >= ecart + timedelta(days=1)),
        "max",
    )
    _last_refresh[actif.symbole] = now
    try:
        _fetch_and_store(db, actif, period)
    except HTTPException:
        pass  # on garde l'historique existant si Yahoo ne répond pas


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

    # Les jours déjà enregistrés sont mis à jour (la bougie du jour évolue
    # pendant la séance) au lieu d'être ignorés (correction 2).
    insert = pg_insert if db.get_bind().dialect.name == "postgresql" else sqlite_insert
    stmt = insert(DonneeMarche).values(rows)
    stmt = stmt.on_conflict_do_update(
        index_elements=["actif_id", "date"],
        set_={
            "ouverture": stmt.excluded.ouverture,
            "haut": stmt.excluded.haut,
            "bas": stmt.excluded.bas,
            "cloture": stmt.excluded.cloture,
            "volume": stmt.excluded.volume,
        },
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


def get_indicators(
    db: Session, symbole: str, period: str = "6mo"
) -> dict:
    """
    Calcule les indicateurs techniques sur l'historique OHLCV.
    Retourne des séries alignées sur les dates.
    """
    actif = get_asset(db, symbole)
    if period not in _PERIODS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Période invalide. Choix : {', '.join(_PERIODS.keys())}",
        )

    # S'assure qu'on a bien 6mo minimum pour la MA50 et le MACD
    lookback_period = period if period in ("6mo", "1y", "2y", "5y", "max") else "6mo"
    candles = get_history(db, symbole, lookback_period)

    if len(candles) < 50:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Pas assez de données pour {symbole} "
                   f"({len(candles)} points, 50 minimum)",
        )

    df = pd.DataFrame(
        [(c.date, float(c.cloture)) for c in candles if c.cloture is not None],
        columns=["date", "close"],
    ).set_index("date")

    # Moyennes mobiles
    df["ma20"] = df["close"].rolling(20).mean()
    df["ma50"] = df["close"].rolling(50).mean()

    # RSI 14
    delta = df["close"].diff()
    gain = delta.where(delta > 0, 0).rolling(14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
    rs = gain / loss.replace(0, np.nan)
    df["rsi14"] = 100 - (100 / (1 + rs))

    # MACD (12, 26, 9)
    ema12 = df["close"].ewm(span=12, adjust=False).mean()
    ema26 = df["close"].ewm(span=26, adjust=False).mean()
    df["macd"] = ema12 - ema26
    df["macd_signal"] = df["macd"].ewm(span=9, adjust=False).mean()

    # Bollinger (20, 2 sigma)
    df["bb_mid"] = df["close"].rolling(20).mean()
    df["bb_std"] = df["close"].rolling(20).std()
    df["bb_high"] = df["bb_mid"] + 2 * df["bb_std"]
    df["bb_low"] = df["bb_mid"] - 2 * df["bb_std"]

    def _series(col: str) -> list[dict]:
        return [
            {"date": idx, "valeur": (None if pd.isna(val) else round(float(val), 6))}
            for idx, val in df[col].items()
        ]

    return {
        "symbole": symbole,
        "period": lookback_period,
        "ma20": _series("ma20"),
        "ma50": _series("ma50"),
        "rsi14": _series("rsi14"),
        "macd": _series("macd"),
        "macd_signal": _series("macd_signal"),
        "bollinger": [
            {
                "date": idx,
                "haut": None if pd.isna(row["bb_high"]) else round(float(row["bb_high"]), 6),
                "milieu": None if pd.isna(row["bb_mid"]) else round(float(row["bb_mid"]), 6),
                "bas": None if pd.isna(row["bb_low"]) else round(float(row["bb_low"]), 6),
            }
            for idx, row in df.iterrows()
        ],
    }