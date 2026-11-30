from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd
from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.models import DonneeMarche, Portefeuille, Position, Utilisateur
from app.schemas.risk import PortfolioRisk, PositionRisk
from app.services.market import _fetch_and_store, get_quote

TRADING_DAYS = 252
RISK_FREE_RATE = 0.03  # 3 % annuel, paramètre pédagogique
DEFAULT_LOOKBACK = 60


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


def _load_closes(db: Session, actif_id: int, symbole: str, lookback_days: int) -> pd.Series:
    """Charge les cloture depuis donnee_marche, fetch si insuffisant."""
    since = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=lookback_days)

    rows = (
        db.query(DonneeMarche.date, DonneeMarche.cloture)
        .filter(
            DonneeMarche.actif_id == actif_id,
            DonneeMarche.date >= since,
            DonneeMarche.cloture.isnot(None),
        )
        .order_by(DonneeMarche.date.asc())
        .all()
    )

    if len(rows) < 20:
        # Pas assez de données en base → fetch depuis yfinance
        period = "3mo" if lookback_days <= 90 else "6mo"
        from app.models import Actif

        actif = db.query(Actif).filter(Actif.id == actif_id).first()
        if actif:
            try:
                _fetch_and_store(db, actif, period)
            except Exception:
                pass
            rows = (
                db.query(DonneeMarche.date, DonneeMarche.cloture)
                .filter(
                    DonneeMarche.actif_id == actif_id,
                    DonneeMarche.date >= since,
                    DonneeMarche.cloture.isnot(None),
                )
                .order_by(DonneeMarche.date.asc())
                .all()
            )

    if not rows:
        return pd.Series(dtype=float)

    series = pd.Series(
        [float(r.cloture) for r in rows],
        index=pd.to_datetime([r.date for r in rows]),
    )
    return series


def _safe_std(x: pd.Series) -> float:
    return float(x.std(ddof=1)) if len(x) > 1 else 0.0


def compute_risk(
    db: Session, user: Utilisateur, lookback_days: int = DEFAULT_LOOKBACK
) -> PortfolioRisk:
    if lookback_days < 20 or lookback_days > 365:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="lookback_days doit être entre 20 et 365",
        )

    portfolio = _get_portefeuille(db, user)
    positions = (
        db.query(Position)
        .options(joinedload(Position.actif))
        .filter(
            Position.portefeuille_id == portfolio.id,
            Position.ouverte.is_(True),
            Position.quantite > 0,
        )
        .all()
    )

    solde = float(portfolio.solde)
    avertissement = None

    if not positions:
        return PortfolioRisk(
            valeur_totale=solde,
            solde=solde,
            valeur_positions=0.0,
            volatilite_annualisee=0.0,
            var_95_montant=0.0,
            var_95_pct=0.0,
            var_99_montant=0.0,
            var_99_pct=0.0,
            sharpe_ratio=0.0,
            rendement_annualise_pct=0.0,
            drawdown_max_pct=0.0,
            concentration_hhi=0.0,
            nombre_positions=0,
            periode_jours=lookback_days,
            avertissement="Aucune position ouverte : le risque est nul (100 % cash).",
            positions=[],
        )

    # 1. Valorisation actuelle de chaque position
    values: dict[int, float] = {}
    prices_hist: dict[int, pd.Series] = {}
    position_metas: list[tuple[Position, float, float]] = []  # (pos, price, value)

    for pos in positions:
        try:
            price, _ = get_quote(pos.actif.symbole)
        except HTTPException:
            price = float(pos.prix_moyen)
        qty = float(pos.quantite)
        value = qty * price
        values[pos.id] = value
        position_metas.append((pos, price, value))
        prices_hist[pos.id] = _load_closes(
            db, pos.actif_id, pos.actif.symbole, lookback_days
        )

    valeur_positions = sum(values.values())
    valeur_totale = solde + valeur_positions

    if valeur_positions == 0:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Valeur des positions nulle, impossible de calculer le risque",
        )

    # 2. Construire le DataFrame des prix, aligner, calculer les rendements
    df_prices = pd.DataFrame(
        {pos.id: prices_hist[pos.id] for pos, _, _ in position_metas}
    ).dropna(how="all")

    if df_prices.empty or len(df_prices) < 5:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Pas assez de données historiques pour calculer le risque",
        )

    df_prices = df_prices.ffill().dropna()
    df_returns = df_prices.pct_change().dropna()

    if df_returns.empty:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Rendements indisponibles",
        )

    # 3. Pondérer par la valeur de chaque position
    weights = pd.Series(
        {pos.id: values[pos.id] / valeur_positions for pos, _, _ in position_metas}
    )
    weights = weights.reindex(df_returns.columns).fillna(0)
    weights = weights / weights.sum()  # renormalise

    portfolio_returns = (df_returns * weights).sum(axis=1)

    # 4. Métriques globales
    vol_annualisee = _safe_std(portfolio_returns) * np.sqrt(TRADING_DAYS)
    rendement_moyen = float(portfolio_returns.mean())
    rendement_annualise = rendement_moyen * TRADING_DAYS

    sharpe = (
        (rendement_annualise - RISK_FREE_RATE) / vol_annualisee
        if vol_annualisee > 0
        else 0.0
    )

    var_95_pct = float(np.percentile(portfolio_returns, 5))
    var_99_pct = float(np.percentile(portfolio_returns, 1))
    var_95_montant = abs(var_95_pct) * valeur_positions
    var_99_montant = abs(var_99_pct) * valeur_positions

    # 5. Drawdown max sur la valeur simulée du portefeuille
    # (quantités actuelles × prix historiques + solde actuel)
    portfolio_values = (df_prices * pd.Series(values)).sum(axis=1) + solde
    running_max = portfolio_values.cummax()
    drawdowns = (portfolio_values - running_max) / running_max
    drawdown_max_pct = float(drawdowns.min()) * 100

    # 6. Concentration (indice de Herfindahl normalisé)
    # HHI = sum(w_i^2) ; normalisé entre 0 (équipondéré) et 1 (concentré)
    raw_hhi = float((weights ** 2).sum())
    n = len(weights)
    hhi_normalise = (raw_hhi - 1 / n) / (1 - 1 / n) if n > 1 else 1.0

    # 7. Détail par position
    position_risks: list[PositionRisk] = []
    for pos, price, value in position_metas:
        col = df_returns[pos.id] if pos.id in df_returns.columns else pd.Series(dtype=float)
        vol_pos = _safe_std(col) * np.sqrt(TRADING_DAYS) if not col.empty else 0.0
        var_pos = abs(float(np.percentile(col, 5))) if not col.empty else 0.0
        # Contribution au risque = w_i × vol_i (approx. naïve sans covariance)
        contribution = (value / valeur_positions) * vol_pos
        position_risks.append(
            PositionRisk(
                position_id=pos.id,
                symbole=pos.actif.symbole,
                quantite=float(pos.quantite),
                prix_actuel=round(price, 2),
                valeur=round(value, 2),
                poids_pct=round(value / valeur_positions * 100, 2),
                volatilite_annualisee=round(vol_pos * 100, 2),
                var_95_pct=round(var_pos * 100, 2),
                var_95_montant=round(var_pos * value, 2),
                contribution_risque_pct=round(contribution * 100, 2),
                jours_donnees=int(col.notna().sum()) if not col.empty else 0,
            )
        )

    if n == 1:
        avertissement = (
            "Portefeuille à une seule position : la diversification est nulle "
            "et le risque est concentré sur un actif."
        )
    elif hhi_normalise > 0.5:
        avertissement = (
            f"Portefeuille concentré (HHI normalisé = {hhi_normalise:.2f}). "
            "Envisager de diversifier pour réduire le risque spécifique."
        )

    return PortfolioRisk(
        valeur_totale=round(valeur_totale, 2),
        solde=round(solde, 2),
        valeur_positions=round(valeur_positions, 2),
        volatilite_annualisee=round(vol_annualisee * 100, 2),
        var_95_montant=round(var_95_montant, 2),
        var_95_pct=round(var_95_pct * 100, 2),
        var_99_montant=round(var_99_montant, 2),
        var_99_pct=round(var_99_pct * 100, 2),
        sharpe_ratio=round(sharpe, 3),
        rendement_annualise_pct=round(rendement_annualise * 100, 2),
        drawdown_max_pct=round(drawdown_max_pct, 2),
        concentration_hhi=round(hhi_normalise, 3),
        nombre_positions=n,
        periode_jours=int(len(portfolio_returns)),
        avertissement=avertissement,
        positions=position_risks,
    )