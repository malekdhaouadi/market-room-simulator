from datetime import datetime
from decimal import Decimal

import numpy as np
import pandas as pd
import shap
from fastapi import HTTPException, status
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.models import (
    Assure,
    ContratAssurance,
    ExplicationActuarielle,
    PredictionActuarielle,
    Sinistre,
    Utilisateur,
)
from app.models.enums import (
    Sexe,
    SituationFamiliale,
    StatutSinistre,
    TypeAssurance,
)
from app.schemas.assurance import (
    AssureResponse,
    ContratResponse,
    RentabiliteResponse,
    ShapFeature,
    SinistreResponse,
    StatsAssuranceResponse,
)

# ----------------------------------------------------------------------
# Constantes actuarielles (documentées dans le rapport)
# ----------------------------------------------------------------------
FRAIS_PCT = 0.15      # frais de gestion
MARGE_PCT = 0.10      # marge de sécurité
MODEL_NAME = "RandomForest (fréquence + sévérité) - synthetic training"

BASE_FREQ = {
    TypeAssurance.AUTO: 0.15,
    TypeAssurance.HABITATION: 0.08,
    TypeAssurance.VIE: 0.02,
    TypeAssurance.SANTE: 0.30,
}
BASE_SEVERITY = {
    TypeAssurance.AUTO: 3000.0,
    TypeAssurance.HABITATION: 5000.0,
    TypeAssurance.VIE: 50000.0,
    TypeAssurance.SANTE: 800.0,
}

FEATURES = [
    "age", "sexe_m", "profession_risque", "marie",
    "revenu_annuel", "type_auto", "type_habitation", "type_vie", "type_sante",
    "duree_mois", "franchise",
]

_MODELS_CACHE: dict | None = None


# ----------------------------------------------------------------------
# Simulateur actuariel (coefficients de sensibilité documentés)
# ----------------------------------------------------------------------
def _compute_freq(
    age: int, sexe_m: bool, prof_risque: bool, marie: bool,
    type_assurance: TypeAssurance, duree_mois: int, franchise: float,
) -> float:
    base = BASE_FREQ[type_assurance]
    f = 1.0

    # Profil
    if type_assurance == TypeAssurance.AUTO:
        if age < 25:
            f *= 1.5
        elif age > 65:
            f *= 1.2
    if type_assurance == TypeAssurance.SANTE:
        if age > 60:
            f *= 1.4
        elif age > 40:
            f *= 1.2
    if type_assurance == TypeAssurance.VIE and age > 60:
        f *= 1.5
    if sexe_m:
        f *= 1.1
    if prof_risque:
        f *= 1.4
    if marie:
        f *= 0.9

    # Paramètres du contrat
    # Contrat plus long → exposition cumulée plus grande (léger effet sur la fréquence annualisée)
    f *= 1.0 + (duree_mois - 12) * 0.005  # 24 mois → +6 %, 60 → +24 %

    # Franchise → moins de petits sinistres déclarés
    f *= max(0.4, 1.0 - franchise / 10000.0)  # 5000 € → -50 %, 10000 €+ → -60 %

    return min(base * f, 0.95)


def _compute_severity(
    age: int, revenu: float, type_assurance: TypeAssurance, franchise: float,
) -> float:
    base = BASE_SEVERITY[type_assurance]
    s = 1.0
    if type_assurance == TypeAssurance.AUTO and age < 25:
        s *= 1.3
    if type_assurance == TypeAssurance.VIE and revenu > 50000:
        s *= 1.5

    # Franchise élevée → les petits sinistres sont absorbés, la sévérité moyenne
    # des sinistres restants augmente (effet de sélection)
    s *= 1.0 + min(0.5, franchise / 20000.0)  # 5000 € → +25 %, cap +50 %

    return base * s


# ----------------------------------------------------------------------
# Entraînement
# ----------------------------------------------------------------------
def _generate_training_data(n: int = 4000) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    rng = np.random.default_rng(42)
    X_rows, y_class, X_reg_rows, y_reg = [], [], [], []

    types = list(TypeAssurance)

    for _ in range(n):
        age = int(rng.integers(18, 81))
        sexe_m = int(rng.integers(0, 2))
        prof_risque = int(rng.integers(0, 2))
        marie = int(rng.integers(0, 2))
        revenu = float(rng.uniform(10000, 120000))
        typ = types[int(rng.integers(0, 4))]

        # Nouveaux paramètres du contrat
        duree_mois = int(rng.integers(1, 121))           # 1 à 120 mois
        franchise = float(rng.uniform(0, 5000))           # 0 à 5000 €

        freq = _compute_freq(age, bool(sexe_m), bool(prof_risque), bool(marie),
                             typ, duree_mois, franchise)
        sev = _compute_severity(age, revenu, typ, franchise)

        survenu = int(rng.random() < freq)

        feat = [
            float(age), float(sexe_m), float(prof_risque), float(marie),
            revenu,
            1.0 if typ == TypeAssurance.AUTO else 0.0,
            1.0 if typ == TypeAssurance.HABITATION else 0.0,
            1.0 if typ == TypeAssurance.VIE else 0.0,
            1.0 if typ == TypeAssurance.SANTE else 0.0,
            float(duree_mois),   # ← nouvelle
            float(franchise),    # ← nouvelle
        ]

        X_rows.append(feat)
        y_class.append(survenu)

        if survenu:
            montant = sev * float(rng.lognormal(mean=0.0, sigma=0.4))
            X_reg_rows.append(feat)
            y_reg.append(montant)

    return (
        np.array(X_rows, dtype=float),
        np.array(y_class, dtype=int),
        np.array(X_reg_rows, dtype=float),
        np.array(y_reg, dtype=float),
    )

def _get_models() -> dict:
    global _MODELS_CACHE
    if _MODELS_CACHE is not None:
        return _MODELS_CACHE

    X, y_class, X_reg, y_reg = _generate_training_data()

    classifier = RandomForestClassifier(
        n_estimators=150, max_depth=8, min_samples_leaf=5,
        random_state=42, n_jobs=-1,
    )
    classifier.fit(X, y_class)

    regressor = RandomForestRegressor(
        n_estimators=150, max_depth=8, min_samples_leaf=5,
        random_state=42, n_jobs=-1,
    )
    regressor.fit(X_reg, y_reg)

    _MODELS_CACHE = {"classifier": classifier, "regressor": regressor}
    return _MODELS_CACHE


# ----------------------------------------------------------------------
# Prédiction
# ----------------------------------------------------------------------
def _build_features(
    assure: Assure, type_assurance: TypeAssurance,
    duree_mois: int = 12, franchise: float = 0.0,
) -> np.ndarray:
    return np.array([[
        float(assure.age),
        1.0 if assure.sexe == Sexe.M else 0.0,
        1.0 if assure.profession_risque else 0.0,
        1.0 if assure.situation_familiale == SituationFamiliale.MARIE else 0.0,
        float(assure.revenu_annuel),
        1.0 if type_assurance == TypeAssurance.AUTO else 0.0,
        1.0 if type_assurance == TypeAssurance.HABITATION else 0.0,
        1.0 if type_assurance == TypeAssurance.VIE else 0.0,
        1.0 if type_assurance == TypeAssurance.SANTE else 0.0,
        float(duree_mois),   # ← nouvelle
        float(franchise),    # ← nouvelle
    ]])

def _shap_top5(classifier, X_row: np.ndarray) -> list[tuple[str, float, float]]:
    explainer = shap.TreeExplainer(classifier)
    sv = explainer.shap_values(X_row)
    if isinstance(sv, list):
        sv = sv[1]
    sv = np.asarray(sv)
    if sv.ndim == 3:
        sv = sv[:, :, 1]
    sv = sv[0]
    pairs = sorted(
        zip(FEATURES, sv, X_row[0]),
        key=lambda t: -abs(float(t[1])),
    )[:5]
    return [(v, float(c), float(val)) for v, c, val in pairs]


def compute_prime(
    assure: Assure, type_assurance: TypeAssurance,
    duree_mois: int = 12, franchise: float = 0.0,
) -> dict:
    models = _get_models()
    X = _build_features(assure, type_assurance, duree_mois, franchise)

    proba = float(models["classifier"].predict_proba(X)[0][1])
    severite = float(models["regressor"].predict(X)[0])
    severite = max(severite, 0.0)

    prime_pure = proba * severite
    denom = max(1.0 - FRAIS_PCT - MARGE_PCT, 0.01)
    prime_commerciale = prime_pure / denom
    marge_estimee = prime_commerciale * MARGE_PCT

    return {
        "probabilite_sinistre": proba,
        "severite_estimee": severite,
        "prime_pure": prime_pure,
        "prime_commerciale": prime_commerciale,
        "marge_estimee": marge_estimee,
        "shap": _shap_top5(models["classifier"], X),
    }


# ----------------------------------------------------------------------
# Seed
# ----------------------------------------------------------------------
ASSURES_SEED = [
    {"nom": "Alice Martin", "age": 28, "sexe": Sexe.F, "profession_risque": False,
     "situation_familiale": SituationFamiliale.MARIE, "revenu_annuel": 45000.0},
    {"nom": "Bob Durand", "age": 22, "sexe": Sexe.M, "profession_risque": False,
     "situation_familiale": SituationFamiliale.CELIBATAIRE, "revenu_annuel": 8000.0},
    {"nom": "Claire Petit", "age": 55, "sexe": Sexe.F, "profession_risque": True,
     "situation_familiale": SituationFamiliale.DIVORCE, "revenu_annuel": 80000.0},
]


def seed_assures(db: Session) -> int:
    if db.query(Assure).count() > 0:
        return 0
    admin = db.query(Utilisateur).order_by(Utilisateur.id).first()
    if not admin:
        return 0
    for a in ASSURES_SEED:
        db.add(Assure(utilisateur_id=admin.id, **a))
    db.commit()
    return len(ASSURES_SEED)


# ----------------------------------------------------------------------
# API métier
# ----------------------------------------------------------------------
def _ensure_owner(assure: Assure, user: Utilisateur) -> None:
    if assure.utilisateur_id != user.id:
        raise HTTPException(404, f"Assuré {assure.id} introuvable")


def create_assure(db: Session, user: Utilisateur, payload) -> AssureResponse:
    a = Assure(
        utilisateur_id=user.id,
        nom=payload.nom,
        age=payload.age,
        sexe=Sexe(payload.sexe),
        profession_risque=payload.profession_risque,
        situation_familiale=SituationFamiliale(payload.situation_familiale),
        revenu_annuel=Decimal(str(payload.revenu_annuel)),
    )
    db.add(a)
    db.commit()
    db.refresh(a)
    return AssureResponse.model_validate(a)


def list_assures(db: Session, user: Utilisateur) -> list[AssureResponse]:
    rows = db.query(Assure).filter(Assure.utilisateur_id == user.id).order_by(Assure.id).all()
    return [AssureResponse.model_validate(a) for a in rows]


def create_contrat(db: Session, user: Utilisateur, payload) -> ContratResponse:
    assure = db.query(Assure).filter(Assure.id == payload.assure_id).first()
    if not assure:
        raise HTTPException(404, f"Assuré {payload.assure_id} introuvable")
    _ensure_owner(assure, user)

    type_assurance = TypeAssurance(payload.type_assurance)
    result = compute_prime(
        assure, type_assurance,
        duree_mois=payload.duree_mois,
        franchise=payload.franchise,
    )

    contrat = ContratAssurance(
        assure_id=assure.id,
        type_assurance=type_assurance,
        duree_mois=payload.duree_mois,
        garanties=payload.garanties,
        franchise=Decimal(str(payload.franchise)),
        prime_annuelle=Decimal(str(round(result["prime_commerciale"], 2))),
    )
    db.add(contrat)
    db.flush()

    pred = PredictionActuarielle(
        contrat_id=contrat.id,
        probabilite_sinistre=Decimal(str(round(result["probabilite_sinistre"], 4))),
        severite_estimee=Decimal(str(round(result["severite_estimee"], 2))),
        prime_pure=Decimal(str(round(result["prime_pure"], 2))),
        prime_commerciale=Decimal(str(round(result["prime_commerciale"], 2))),
        marge_estimee=Decimal(str(round(result["marge_estimee"], 2))),
        modele=MODEL_NAME,
    )
    db.add(pred)
    db.flush()

    for var, contrib, _val in result["shap"]:
        db.add(ExplicationActuarielle(
            prediction_id=pred.id,
            variable=var,
            contribution=Decimal(str(round(contrib, 6))),
        ))

    db.commit()
    db.refresh(contrat)
    return _to_contrat_response(contrat, pred, result["shap"])


def list_contrats(db: Session, user: Utilisateur) -> list[ContratResponse]:
    rows = (
        db.query(ContratAssurance)
        .options(
            joinedload(ContratAssurance.assure),
            joinedload(ContratAssurance.predictions),
        )
        .join(Assure, Assure.id == ContratAssurance.assure_id)
        .filter(Assure.utilisateur_id == user.id)
        .order_by(ContratAssurance.id.desc())
        .all()
    )
    return [_to_contrat_response(c) for c in rows]


def get_contrat_or_404(db: Session, user: Utilisateur, contrat_id: int) -> ContratAssurance:
    c = (
        db.query(ContratAssurance)
        .options(joinedload(ContratAssurance.assure), joinedload(ContratAssurance.predictions))
        .filter(ContratAssurance.id == contrat_id)
        .first()
    )
    if not c:
        raise HTTPException(404, f"Contrat {contrat_id} introuvable")
    _ensure_owner(c.assure, user)
    return c


def declare_sinistre(db: Session, user: Utilisateur, contrat_id: int, payload) -> SinistreResponse:
    contrat = get_contrat_or_404(db, user, contrat_id)
    if not contrat.actif:
        raise HTTPException(400, "Contrat inactif, impossible de déclarer un sinistre")

    s = Sinistre(
        contrat_id=contrat.id,
        type_sinistre=payload.type_sinistre,
        montant=Decimal(str(payload.montant)),
        description=payload.description,
        statut=StatutSinistre.DECLARE,
    )
    db.add(s)
    db.commit()
    db.refresh(s)
    return SinistreResponse.model_validate(s)


def list_sinistres(db: Session, user: Utilisateur, contrat_id: int) -> list[SinistreResponse]:
    contrat = get_contrat_or_404(db, user, contrat_id)
    rows = (
        db.query(Sinistre)
        .filter(Sinistre.contrat_id == contrat.id)
        .order_by(Sinistre.date_survenance.desc())
        .all()
    )
    return [SinistreResponse.model_validate(s) for s in rows]


def rentabilite(db: Session, user: Utilisateur, contrat_id: int) -> RentabiliteResponse:
    contrat = get_contrat_or_404(db, user, contrat_id)
    pred = contrat.predictions[-1] if contrat.predictions else None

    # Somme des sinistres
    declares = (
        db.query(func.coalesce(func.sum(Sinistre.montant), 0))
        .filter(Sinistre.contrat_id == contrat.id, Sinistre.statut != StatutSinistre.REJETE)
        .scalar()
    )
    payes = (
        db.query(func.coalesce(func.sum(Sinistre.montant), 0))
        .filter(Sinistre.contrat_id == contrat.id, Sinistre.statut == StatutSinistre.INDEMNISE)
        .scalar()
    )
    nb = db.query(func.count(Sinistre.id)).filter(Sinistre.contrat_id == contrat.id).scalar() or 0

    prime = float(contrat.prime_annuelle)
    declares_f = float(declares)
    payes_f = float(payes)
    ratio = declares_f / prime if prime > 0 else 0.0
    profit = prime - declares_f

    if ratio < 0.5:
        interpretation = f"Contrat très rentable (ratio S/P = {ratio:.0%})"
    elif ratio < 1.0:
        interpretation = f"Contrat rentable (ratio S/P = {ratio:.0%})"
    elif ratio < 1.5:
        interpretation = f"Contrat à surveiller (ratio S/P = {ratio:.0%})"
    else:
        interpretation = f"Contrat déficitaire (ratio S/P = {ratio:.0%})"

    return RentabiliteResponse(
        contrat_id=contrat.id,
        prime_annuelle=round(prime, 2),
        prime_pure=round(float(pred.prime_pure), 2) if pred else 0.0,
        marge_estimee=round(float(pred.marge_estimee), 2) if pred else 0.0,
        sinistres_total_declares=round(declares_f, 2),
        sinistres_total_payes=round(payes_f, 2),
        nb_sinistres=nb,
        ratio_sinistralite=round(ratio, 3),
        profit_estime=round(profit, 2),
        interpretation=interpretation,
    )


def stats_globales(db: Session, user: Utilisateur) -> StatsAssuranceResponse:
    assures = db.query(Assure).filter(Assure.utilisateur_id == user.id).all()
    assure_ids = [a.id for a in assures]

    contrats = (
        db.query(ContratAssurance)
        .filter(ContratAssurance.assure_id.in_(assure_ids) if assure_ids else False)
        .all()
    )
    contrat_ids = [c.id for c in contrats]

    primes_total = sum(float(c.prime_annuelle) for c in contrats)
    sinistres = (
        db.query(Sinistre)
        .filter(Sinistre.contrat_id.in_(contrat_ids) if contrat_ids else False)
        .all()
    )
    declares = sum(float(s.montant) for s in sinistres if s.statut != StatutSinistre.REJETE)
    payes = sum(float(s.montant) for s in sinistres if s.statut == StatutSinistre.INDEMNISE)

    marges = (
        db.query(func.coalesce(func.sum(PredictionActuarielle.marge_estimee), 0))
        .filter(PredictionActuarielle.contrat_id.in_(contrat_ids) if contrat_ids else False)
        .scalar()
    )

    repartition: dict[str, dict] = {}
    for c in contrats:
        k = c.type_assurance.value
        if k not in repartition:
            repartition[k] = {"type": k, "nb_contrats": 0, "prime_moyenne": 0.0, "_sum": 0.0}
        repartition[k]["nb_contrats"] += 1
        repartition[k]["_sum"] += float(c.prime_annuelle)

    for k, v in repartition.items():
        v["prime_moyenne"] = round(v.pop("_sum") / v["nb_contrats"], 2) if v["nb_contrats"] else 0.0

    return StatsAssuranceResponse(
        nb_assures=len(assures),
        nb_contrats=len(contrats),
        primes_collectees_total=round(primes_total, 2),
        sinistres_declares_total=round(declares, 2),
        sinistres_payes_total=round(payes, 2),
        ratio_sinistralite_global=round(declares / primes_total, 3) if primes_total else 0.0,
        marge_estimee_totale=round(float(marges), 2),
        repartition_par_type=list(repartition.values()),
    )


def _to_contrat_response(
    c: ContratAssurance,
    pred: PredictionActuarielle | None = None,
    shap_pairs: list | None = None,
) -> ContratResponse:
    if pred is None:
        pred = c.predictions[-1] if c.predictions else None

    explications: list[ShapFeature] = []
    if pred is not None:
        if shap_pairs is not None:
            explications = [
                ShapFeature(variable=v, contribution=round(cv, 6), valeur=round(val, 4))
                for v, cv, val in shap_pairs
            ]
        else:
            explications = [
                ShapFeature(variable=e.variable, contribution=float(e.contribution), valeur=0.0)
                for e in pred.explications
            ]

    return ContratResponse(
        id=c.id,
        assure_id=c.assure_id,
        assure_nom=c.assure.nom,
        type_assurance=c.type_assurance.value,
        duree_mois=c.duree_mois,
        garanties=c.garanties,
        franchise=float(c.franchise),
        prime_annuelle=float(c.prime_annuelle),
        date_debut=c.date_debut,
        actif=c.actif,
        probabilite_sinistre=round(float(pred.probabilite_sinistre), 4) if pred else 0.0,
        severite_estimee=round(float(pred.severite_estimee), 2) if pred else 0.0,
        prime_pure=round(float(pred.prime_pure), 2) if pred else 0.0,
        marge_estimee=round(float(pred.marge_estimee), 2) if pred else 0.0,
        modele=pred.modele if pred else MODEL_NAME,
        explications=explications,
        avertissement=(
            "Prime calculée par un modèle actuariel pédagogique "
            "(fréquence × sévérité + chargement). "
            "Ne remplace pas un tarif réglementaire."
        ),
    )

def simuler(db: Session, payload) -> dict:
    """
    Calcule une prime sans rien persister.
    Utile pour une démo interactive (sliders Streamlit).
    """
    # Objet Assure non attaché : on ne commit pas, on s'en sert juste pour build_features
    assure_tmp = Assure(
        utilisateur_id=0,  # valeur bidon, jamais persistée
        nom="simulation",
        age=payload.age,
        sexe=Sexe(payload.sexe),
        profession_risque=payload.profession_risque,
        situation_familiale=SituationFamiliale(payload.situation_familiale),
        revenu_annuel=Decimal(str(payload.revenu_annuel)),
    )
    type_assurance = TypeAssurance(payload.type_assurance)
    return compute_prime(
        assure_tmp, type_assurance,
        duree_mois=payload.duree_mois,
        franchise=payload.franchise,
    )

def update_sinistre_statut(
    db: Session, user: Utilisateur, sinistre_id: int, new_statut: str
) -> SinistreResponse:
    sinistre = (
        db.query(Sinistre)
        .options(joinedload(Sinistre.contrat).joinedload(ContratAssurance.assure))
        .filter(Sinistre.id == sinistre_id)
        .first()
    )
    if not sinistre:
        raise HTTPException(404, f"Sinistre {sinistre_id} introuvable")
    _ensure_owner(sinistre.contrat.assure, user)

    try:
        sinistre.statut = StatutSinistre(new_statut)
    except ValueError:
        raise HTTPException(
            400,
            f"Statut invalide : {new_statut}. "
            f"Choix : DECLARE, EN_COURS, INDEMNISE, REJETE",
        )

    db.commit()
    db.refresh(sinistre)
    return SinistreResponse.model_validate(sinistre)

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
            detail=f"Pas assez de données pour {symbole} ({len(candles)} points, 50 minimum)",
        )

    df = pd.DataFrame(
        [(c.date, float(c.cloture)) for c in candles if c.cloture is not None],
        columns=["date", "close"],
    ).set_index("date")

    # --- Moyennes mobiles ---
    df["ma20"] = df["close"].rolling(20).mean()
    df["ma50"] = df["close"].rolling(50).mean()

    # --- RSI 14 ---
    delta = df["close"].diff()
    gain = delta.where(delta > 0, 0).rolling(14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
    rs = gain / loss.replace(0, np.nan)
    df["rsi14"] = 100 - (100 / (1 + rs))

    # --- MACD (12, 26, 9) ---
    ema12 = df["close"].ewm(span=12, adjust=False).mean()
    ema26 = df["close"].ewm(span=26, adjust=False).mean()
    df["macd"] = ema12 - ema26
    df["macd_signal"] = df["macd"].ewm(span=9, adjust=False).mean()

    # --- Bollinger (20, 2σ) ---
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


def provisionnement(db: Session, user: Utilisateur) -> dict:
    """
    Provisionnement actuariel :
    - pertes attendues sur contrats actifs (prime pure cumulée)
    - sinistres déclarés non encore payés (DECLARE ou EN_COURS)
    """
    assures = db.query(Assure).filter(Assure.utilisateur_id == user.id).all()
    if not assures:
        return {
            "nb_contrats_actifs": 0,
            "prime_pure_totale": 0.0,
            "sinistres_declares_non_payes": 0.0,
            "provision_totale": 0.0,
            "par_type": [],
            "avertissement": "Aucun assuré enregistré.",
        }

    assure_ids = [a.id for a in assures]
    contrats = (
        db.query(ContratAssurance)
        .options(
            joinedload(ContratAssurance.predictions),
            joinedload(ContratAssurance.sinistres),
        )
        .filter(
            ContratAssurance.assure_id.in_(assure_ids),
            ContratAssurance.actif.is_(True),
        )
        .all()
    )

    if not contrats:
        return {
            "nb_contrats_actifs": 0,
            "prime_pure_totale": 0.0,
            "sinistres_declares_non_payes": 0.0,
            "provision_totale": 0.0,
            "par_type": [],
            "avertissement": "Aucun contrat actif.",
        }

    # Agrégation par type
    par_type_dict: dict[str, dict] = {}
    total_prime_pure = 0.0
    total_non_payes = 0.0

    for c in contrats:
        k = c.type_assurance.value
        if k not in par_type_dict:
            par_type_dict[k] = {
                "type_assurance": k,
                "nb_contrats_actifs": 0,
                "prime_pure_totale": 0.0,
                "sinistres_declares_non_payes": 0.0,
            }

        par_type_dict[k]["nb_contrats_actifs"] += 1

        # Prime pure annuelle du contrat (dernière prédiction)
        if c.predictions:
            pp = float(c.predictions[-1].prime_pure)
            par_type_dict[k]["prime_pure_totale"] += pp
            total_prime_pure += pp

        # Sinistres déclarés non payés
        for s in c.sinistres:
            if s.statut in (StatutSinistre.DECLARE, StatutSinistre.EN_COURS):
                montant = float(s.montant)
                par_type_dict[k]["sinistres_declares_non_payes"] += montant
                total_non_payes += montant

    items = []
    for v in par_type_dict.values():
        v["prime_pure_totale"] = round(v["prime_pure_totale"], 2)
        v["sinistres_declares_non_payes"] = round(v["sinistres_declares_non_payes"], 2)
        v["provision_totale"] = round(
            v["prime_pure_totale"] + v["sinistres_declares_non_payes"], 2
        )
        items.append(v)

    return {
        "nb_contrats_actifs": len(contrats),
        "prime_pure_totale": round(total_prime_pure, 2),
        "sinistres_declares_non_payes": round(total_non_payes, 2),
        "provision_totale": round(total_prime_pure + total_non_payes, 2),
        "par_type": items,
        "avertissement": (
            "Provisionnement pédagogique : pertes attendues sur contrats actifs "
            "(prime pure cumulée) + sinistres déclarés non payés. "
            "N'intègre pas les provisions mathématiques de long terme."
        ),
    }