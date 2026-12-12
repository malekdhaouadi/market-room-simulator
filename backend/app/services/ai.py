from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd
import shap
from fastapi import HTTPException, status
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import accuracy_score, roc_auc_score
from sklearn.model_selection import TimeSeriesSplit
from sqlalchemy.orm import Session

from app.models import Actif, DonneeMarche, Explication, Prediction
from app.schemas.ai import PredictionResponse, ShapFeature
from app.services.market import _fetch_and_store, get_quote

# ----- Cache en mémoire : {symbole: (model, métriques, trained_at)} -----
_MODEL_CACHE: dict[str, tuple[HistGradientBoostingClassifier, dict, datetime]] = {}
_MODEL_TTL = timedelta(hours=6)
_MIN_TRAIN_ROWS = 60
_MIN_PREDICT_ROWS = 30

FEATURES = [
    "ret_1",
    "ret_5",
    "ret_10",
    "ma5_ratio",
    "ma20_ratio",
    "rsi_14",
    "vol_20",
    "volume_ratio",
]

# Correction 4B : modèle choisi par banc d'essai (15 actifs, 5 ans, validation glissante
# sur 5 périodes) parmi naïf, régression logistique, Random Forest et Gradient Boosting.
MODEL_NAME = "GradientBoosting(max_depth=3, lr=0.05, n=200)"
N_PERIODES_VALIDATION = 5


# ----------------------------------------------------------------------
# Feature engineering
# ----------------------------------------------------------------------
def _load_dataframe(db: Session, actif: Actif, min_rows: int = _MIN_TRAIN_ROWS) -> pd.DataFrame | None:
    def _query():
        rows = (
            db.query(DonneeMarche.date, DonneeMarche.cloture, DonneeMarche.volume)
            .filter(
                DonneeMarche.actif_id == actif.id,
                DonneeMarche.cloture.isnot(None),
            )
            .order_by(DonneeMarche.date.asc())
            .all()
        )
        return rows

    rows = _query()
    if len(rows) < min_rows:
        try:
            _fetch_and_store(db, actif, "2y")
        except Exception:
            pass
        rows = _query()

    if not rows:
        return None

    df = pd.DataFrame(
        [(r.date, float(r.cloture), float(r.volume or 0)) for r in rows],
        columns=["date", "close", "volume"],
    ).set_index("date")

    # Rendements
    df["ret_1"] = df["close"].pct_change(1)
    df["ret_5"] = df["close"].pct_change(5)
    df["ret_10"] = df["close"].pct_change(10)

    # Ratios de moyennes mobiles
    df["ma5"] = df["close"].rolling(5).mean()
    df["ma20"] = df["close"].rolling(20).mean()
    df["ma5_ratio"] = df["close"] / df["ma5"] - 1
    df["ma20_ratio"] = df["close"] / df["ma20"] - 1

    # RSI 14
    delta = df["close"].diff()
    gain = delta.where(delta > 0, 0).rolling(14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
    rs = gain / loss.replace(0, np.nan)
    df["rsi_14"] = 100 - (100 / (1 + rs))

    # Volatilité 20 jours
    df["vol_20"] = df["ret_1"].rolling(20).std()

    # Volume relatif
    df["vol_ma20"] = df["volume"].rolling(20).mean()
    df["volume_ratio"] = df["volume"] / df["vol_ma20"].replace(0, np.nan)

    # Target : lendemain en hausse = 1. Le dernier jour, dont le lendemain n'est pas
    # encore connu, reçoit NaN et sort de l'entraînement (correction 4).
    futur = df["close"].shift(-1)
    df["target"] = np.where(futur.isna(), np.nan, (futur > df["close"]).astype(float))

    return df


# ----------------------------------------------------------------------
# Entraînement / cache
# ----------------------------------------------------------------------
def _new_model() -> HistGradientBoostingClassifier:
    return HistGradientBoostingClassifier(
        max_depth=3, learning_rate=0.05, max_iter=200, random_state=42,
    )


def _train_model(db: Session, actif: Actif) -> tuple[HistGradientBoostingClassifier, dict]:
    df = _load_dataframe(db, actif, min_rows=_MIN_TRAIN_ROWS)
    if df is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Pas de données historiques pour {actif.symbole}",
        )

    train = df.dropna(subset=FEATURES + ["target"]).copy()
    if len(train) < _MIN_TRAIN_ROWS:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Pas assez de données pour entraîner ({len(train)} lignes, "
            f"{_MIN_TRAIN_ROWS} minimum)",
        )

    X = train[FEATURES].astype(float)
    y = train["target"].astype(int)

    # Validation glissante (correction 4B) : 5 périodes successives, le modèle est
    # toujours testé sur des jours postérieurs à ceux qu'il a vus.
    acc, acc_naif, aucs = [], [], []
    for tr, te in TimeSeriesSplit(n_splits=N_PERIODES_VALIDATION, gap=1).split(X):
        if y.iloc[tr].nunique() < 2:
            continue
        m = _new_model().fit(X.iloc[tr], y.iloc[tr])
        proba = m.predict_proba(X.iloc[te])[:, 1]
        acc.append(accuracy_score(y.iloc[te], (proba >= 0.5).astype(int)))
        majorite = int(y.iloc[tr].mean() >= 0.5)
        acc_naif.append(float((y.iloc[te] == majorite).mean()))
        if y.iloc[te].nunique() > 1:
            aucs.append(roc_auc_score(y.iloc[te], proba))

    model = _new_model().fit(X, y)
    metrics = {
        "accuracy_validation": float(np.mean(acc)) if acc else float("nan"),
        "accuracy_naif": float(np.mean(acc_naif)) if acc_naif else float("nan"),
        "auc_validation": float(np.mean(aucs)) if aucs else float("nan"),
        "accuracy_train": float(model.score(X, y)),
        "background": X.iloc[-200:],   # échantillon de référence pour SHAP
    }
    return model, metrics


def _get_or_train_model(
    db: Session, actif: Actif, force_retrain: bool = False
) -> tuple[HistGradientBoostingClassifier, dict]:
    now = datetime.now(timezone.utc)
    cached = _MODEL_CACHE.get(actif.symbole)

    if not force_retrain and cached:
        model, metrics, trained_at = cached
        if now - trained_at < _MODEL_TTL:
            return model, metrics

    model, metrics = _train_model(db, actif)
    _MODEL_CACHE[actif.symbole] = (model, metrics, now)
    return model, metrics


# ----------------------------------------------------------------------
# Prédiction + SHAP
# ----------------------------------------------------------------------
def _shap_matrix(model, X: pd.DataFrame, background: pd.DataFrame) -> np.ndarray:
    """Valeurs SHAP (n_échantillons, n_variables) pour la classe « hausse »."""
    try:
        sv = shap.TreeExplainer(model).shap_values(X)
    except Exception:
        # Repli si la version de SHAP ne lit pas ce type d'arbre : explication par
        # perturbation sur la probabilité de hausse (plus lente, même interprétation).
        explainer = shap.Explainer(lambda d: model.predict_proba(d)[:, 1], background)
        sv = explainer(X).values
    if isinstance(sv, list):
        sv = sv[1]
    sv = np.asarray(sv)
    if sv.ndim == 3:
        sv = sv[:, :, 1]
    return sv


def _compute_shap(model, X_row: pd.DataFrame, background: pd.DataFrame) -> np.ndarray:
    return _shap_matrix(model, X_row, background)[0]  # (n_features,)


def predict(
    db: Session,
    actif_symbole: str,
    force_retrain: bool = False,
) -> PredictionResponse:
    actif = db.query(Actif).filter(Actif.symbole == actif_symbole).first()
    if not actif:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Actif inconnu : {actif_symbole}",
        )

    model, metrics = _get_or_train_model(db, actif, force_retrain)

    # Construire la ligne de features pour AUJOURD'HUI (dernière date dispo)
    df = _load_dataframe(db, actif, min_rows=_MIN_PREDICT_ROWS)
    if df is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Données insuffisantes pour prédire",
        )

    df_pred = df.dropna(subset=FEATURES)
    if df_pred.empty:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Pas assez d'historique pour calculer les features du jour",
        )

    X_last = df_pred[FEATURES].iloc[[-1]].astype(float)

    # Prédiction
    proba = model.predict_proba(X_last)[0]
    pred_class = int(np.argmax(proba))
    confiance = float(proba[pred_class])
    direction = "HAUSSE" if pred_class == 1 else "BAISSE"

    # Prix actuel (via quote, fallback close)
    try:
        prix_actuel, _ = get_quote(actif.symbole)
    except HTTPException:
        prix_actuel = float(df_pred["close"].iloc[-1])

    # SHAP
    contribs = _compute_shap(model, X_last, metrics["background"])
    feature_values = X_last.iloc[0]

    # Top 5 par |contribution|
    pairs = sorted(
        zip(FEATURES, contribs, feature_values.values),
        key=lambda t: -abs(float(t[1])),
    )[:5]

    # Persistance en base
    prediction_row = Prediction(
        actif_id=actif.id,
        direction=direction,
        confiance=confiance,
        modele=MODEL_NAME,
    )
    db.add(prediction_row)
    db.flush()

    for var, contrib, val in pairs:
        db.add(
            Explication(
                prediction_id=prediction_row.id,
                variable=var,
                contribution=float(contrib),
            )
        )

    db.commit()
    db.refresh(prediction_row)

    return PredictionResponse(
        id=prediction_row.id,
        symbole=actif.symbole,
        direction=direction,
        confiance=round(confiance, 4),
        prix_actuel=round(prix_actuel, 4),
        modele=MODEL_NAME,
        date=prediction_row.date,
        accuracy_train=round(metrics["accuracy_train"], 4),
        accuracy_validation=_r4(metrics["accuracy_validation"]),
        accuracy_naif=_r4(metrics["accuracy_naif"]),
        auc_validation=_r4(metrics["auc_validation"]),
        explications=[
            ShapFeature(
                variable=var,
                contribution=round(float(contrib), 5),
                valeur=round(float(val), 5),
            )
            for var, contrib, val in pairs
        ],
        avertissement=(
            "Prédiction pédagogique générée par un modèle de Machine Learning. "
            "Ne constitue pas un conseil financier. Mesuré sur des périodes que le modèle "
            f"n'avait pas vues, il a eu raison {metrics['accuracy_validation']:.1%} du temps, "
            f"contre {metrics['accuracy_naif']:.1%} pour la référence naïve "
            "(prédire toujours la tendance majoritaire) : la direction du lendemain reste "
            "très difficile à prévoir."
        ),
    )


def _r4(x: float) -> float | None:
    return None if x != x else round(x, 4)  # NaN -> None


def get_history(db: Session, actif_symbole: str, limit: int = 10) -> list[Prediction]:
    actif = db.query(Actif).filter(Actif.symbole == actif_symbole).first()
    if not actif:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Actif inconnu : {actif_symbole}",
        )
    return (
        db.query(Prediction)
        .filter(Prediction.actif_id == actif.id)
        .order_by(Prediction.date.desc())
        .limit(limit)
        .all()
    )


def invalidate_cache(symbole: str | None = None) -> int:
    """Vide le cache des modèles (tous ou un seul symbole)."""
    global _MODEL_CACHE
    if symbole is None:
        n = len(_MODEL_CACHE)
        _MODEL_CACHE = {}
        return n
    existed = symbole in _MODEL_CACHE
    _MODEL_CACHE.pop(symbole, None)
    return 1 if existed else 0


def global_importance(
    db: Session, actif_symbole: str, n_samples: int = 100
) -> dict:
    """
    Importance globale des features : moyenne des |SHAP| sur N échantillons.
    Complète les explications locales (top 5 par prédiction).
    """
    actif = db.query(Actif).filter(Actif.symbole == actif_symbole).first()
    if not actif:
        raise HTTPException(404, f"Actif inconnu : {actif_symbole}")

    model, metrics = _get_or_train_model(db, actif)

    df = _load_dataframe(db, actif, min_rows=_MIN_PREDICT_ROWS)
    if df is None:
        raise HTTPException(503, "Données insuffisantes")

    df_clean = df.dropna(subset=FEATURES)
    if len(df_clean) < n_samples:
        n_samples = len(df_clean)
    if n_samples < 10:
        raise HTTPException(
            503,
            f"Pas assez d'échantillons pour l'importance globale "
            f"({n_samples}, 10 minimum)",
        )

    # Prend les N dernières lignes
    X_sample = df_clean[FEATURES].iloc[-n_samples:].astype(float)

    sv = _shap_matrix(model, X_sample, metrics["background"])

    # Moyenne des |contributions| par feature
    mean_abs = np.abs(sv).mean(axis=0)
    total = float(mean_abs.sum()) or 1.0

    pairs = sorted(
        zip(FEATURES, mean_abs),
        key=lambda t: -float(t[1]),
    )

    features = [
        {
            "variable": var,
            "importance_moyenne": round(float(val), 6),
            "importance_pct": round(float(val) / total * 100, 2),
        }
        for var, val in pairs
    ]

    top = features[0]
    interpretation = (
        f"Sur les {n_samples} dernières observations de {actif.symbole}, "
        f"la variable la plus influente est « {top['variable']} » "
        f"({top['importance_pct']:.1f}% de l'importance totale). "
        f"Exactitude en validation glissante : {metrics['accuracy_validation']:.1%} "
        f"(référence naïve : {metrics['accuracy_naif']:.1%})."
    )

    return {
        "symbole": actif.symbole,
        "n_samples": n_samples,
        "modele": MODEL_NAME,
        "features": features,
        "interpretation": interpretation,
    }