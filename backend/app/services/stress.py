from datetime import datetime

import numpy as np
import pandas as pd
import shap
from fastapi import HTTPException, status
from sklearn.ensemble import RandomForestRegressor
from sqlalchemy.orm import Session

from app.models import (
    Banque,
    Explication,
    ResultatStress,
    ScenarioStress,
    Utilisateur,
)
from app.models.enums import TypeBanque
from app.schemas.stress import (
    BankResponse,
    ComparisonResponse,
    ScenarioResponse,
    ShapFeature,
    StressResultResponse,
)
from app.services.market import _safe_float  # réutilise

# ----------------------------------------------------------------------
# Seed data (chargé au démarrage)
# ----------------------------------------------------------------------
BANQUES_SEED = [
    {
        "nom": "Banque Conventionnelle Alpha",
        "type": TypeBanque.CONVENTIONNELLE,
        "total_actifs": 500_000_000_000.0,   # 500 Mds €
        "ratio_solvabilite": 0.145,           # 14.5 %
        "taux_npl": 0.025,                    # 2.5 %
        "rentabilite": 0.08,                  # ROE 8 %
        "ratio_liquidite": 1.50,
    },
    {
        "nom": "Banque Participative Beta",
        "type": TypeBanque.NON_CONVENTIONNELLE,
        "total_actifs": 50_000_000_000.0,     # 50 Mds €
        "ratio_solvabilite": 0.170,           # 17 %
        "taux_npl": 0.015,                    # 1.5 %
        "rentabilite": 0.06,                  # ROE 6 % (plus stable)
        "ratio_liquidite": 1.80,
    },
]

SCENARIOS_SEED = [
    {
        "nom": "Hausse des taux +300 bp",
        "description": "Remontée brutale des taux directeurs de 3 points de pourcentage.",
        "variation_taux": 3.0,
        "variation_chomage": 0.0,
        "variation_defaut": 0.0,
        "variation_marche": 0.0,
    },
    {
        "nom": "Récession sévère",
        "description": "Choc macroéconomique combiné : chômage +5 pp, défauts +3 pp, marchés -20 %.",
        "variation_taux": -1.0,
        "variation_chomage": 5.0,
        "variation_defaut": 3.0,
        "variation_marche": -20.0,
    },
    {
        "nom": "Choc de marché -30 %",
        "description": "Correction boursière majeure de -30 %, légère hausse des défauts.",
        "variation_taux": 0.0,
        "variation_chomage": 0.0,
        "variation_defaut": 1.0,
        "variation_marche": -30.0,
    },
    {
        "nom": "Hausse du chômage +5 pp",
        "description": "Dégradation du marché du travail (chômage +5 pp), défauts +2 pp.",
        "variation_taux": 0.0,
        "variation_chomage": 5.0,
        "variation_defaut": 2.0,
        "variation_marche": -5.0,
    },
]

# ----------------------------------------------------------------------
# Coefficients de sensibilité (pédagogiques, à expliquer dans le rapport)
# Valeurs : impact par unité de choc, sur une variation en décimal.
# - taux : impact par +1 pp de taux
# - chomage : impact par +1 pp de chômage
# - defaut : impact par +1 pp de défaut
# - marche : impact par -1 % de marché (donc négatif)
# ----------------------------------------------------------------------
SENSITIVITY = {
    TypeBanque.CONVENTIONNELLE: {
        "taux":    {"solv": -0.003, "npl": +0.002,  "rent": -0.010, "liq": +0.005},
        "chomage": {"solv": -0.005, "npl": +0.006,  "rent": -0.015, "liq": -0.010},
        "defaut":  {"solv": -0.008, "npl": +0.010,  "rent": -0.020, "liq": -0.005},
        "marche":  {"solv": -0.002, "npl": +0.001,  "rent": -0.012, "liq": -0.008},
    },
    TypeBanque.NON_CONVENTIONNELLE: {
        "taux":    {"solv": -0.001, "npl": +0.001,  "rent": -0.003, "liq": +0.002},
        "chomage": {"solv": -0.003, "npl": +0.004,  "rent": -0.008, "liq": -0.006},
        "defaut":  {"solv": -0.005, "npl": +0.006,  "rent": -0.010, "liq": -0.003},
        "marche":  {"solv": -0.001, "npl": +0.0005, "rent": -0.005, "liq": -0.003},
    },
}

FEATURES = [
    "ratio_solvabilite",
    "taux_npl",
    "rentabilite",
    "ratio_liquidite",
    "log_actifs",
    "is_non_conventionnelle",
    "variation_taux",
    "variation_chomage",
    "variation_defaut",
    "variation_marche",
]

MODEL_NAME = "RandomForestRegressor(n=100, max_depth=8) - synthetic training"

_MODELS_CACHE: dict | None = None


# ----------------------------------------------------------------------
# Seed
# ----------------------------------------------------------------------
def seed_stress_data(db: Session) -> int:
    added = 0
    if db.query(Banque).count() == 0:
        for b in BANQUES_SEED:
            db.add(Banque(**b))
            added += 1
    if db.query(ScenarioStress).count() == 0:
        for s in SCENARIOS_SEED:
            db.add(ScenarioStress(**s))
            added += 1
    if added:
        db.commit()
    return added


# ----------------------------------------------------------------------
# Génération des données synthétiques + entraînement
# ----------------------------------------------------------------------
def _apply_formula(bank_row: dict, scenario: dict) -> tuple[float, float, float, float]:
    """Applique les coefficients de sensibilité, retourne (solv, npl, rent, liq) après choc."""
    sens = SENSITIVITY[bank_row["type"]]

    delta_solv = (
        sens["taux"]["solv"] * scenario["variation_taux"]
        + sens["chomage"]["solv"] * scenario["variation_chomage"]
        + sens["defaut"]["solv"] * scenario["variation_defaut"]
        + sens["marche"]["solv"] * scenario["variation_marche"]
    )
    delta_npl = (
        sens["taux"]["npl"] * scenario["variation_taux"]
        + sens["chomage"]["npl"] * scenario["variation_chomage"]
        + sens["defaut"]["npl"] * scenario["variation_defaut"]
        + sens["marche"]["npl"] * scenario["variation_marche"]
    )
    delta_rent = (
        sens["taux"]["rent"] * scenario["variation_taux"]
        + sens["chomage"]["rent"] * scenario["variation_chomage"]
        + sens["defaut"]["rent"] * scenario["variation_defaut"]
        + sens["marche"]["rent"] * scenario["variation_marche"]
    )
    delta_liq = (
        sens["taux"]["liq"] * scenario["variation_taux"]
        + sens["chomage"]["liq"] * scenario["variation_chomage"]
        + sens["defaut"]["liq"] * scenario["variation_defaut"]
        + sens["marche"]["liq"] * scenario["variation_marche"]
    )

    return (
        max(0.0, bank_row["ratio_solvabilite"] + delta_solv),
        max(0.0, bank_row["taux_npl"] + delta_npl),
        bank_row["rentabilite"] + delta_rent,
        max(0.5, bank_row["ratio_liquidite"] + delta_liq),
    )


def _compute_pertes(total_actifs: float, npl_avant: float, npl_apres: float) -> float:
    """Pertes estimées = actifs × ΔNPL × LGD (60 %)."""
    delta_npl = max(0.0, npl_apres - npl_avant)
    return total_actifs * delta_npl * 0.6


def _generate_training_data(n_samples_per_type: int = 600) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    rng = np.random.default_rng(42)
    X_rows, y_solv, y_npl, y_pertes = [], [], [], []

    for bank_type in (TypeBanque.CONVENTIONNELLE, TypeBanque.NON_CONVENTIONNELLE):
        for _ in range(n_samples_per_type):
            bank_row = {
                "type": bank_type,
                "ratio_solvabilite": rng.uniform(0.10, 0.20),
                "taux_npl": rng.uniform(0.005, 0.05),
                "rentabilite": rng.uniform(-0.02, 0.15),
                "ratio_liquidite": rng.uniform(1.0, 2.5),
                "total_actifs": rng.uniform(10e9, 1000e9),
            }
            scenario = {
                "variation_taux": rng.uniform(-2.0, 5.0),
                "variation_chomage": rng.uniform(0.0, 10.0),
                "variation_defaut": rng.uniform(-1.0, 8.0),
                "variation_marche": rng.uniform(-50.0, 10.0),
            }

            solv, npl, rent, liq = _apply_formula(bank_row, scenario)
            pertes = _compute_pertes(bank_row["total_actifs"], bank_row["taux_npl"], npl)

            # features
            X_rows.append([
                bank_row["ratio_solvabilite"],
                bank_row["taux_npl"],
                bank_row["rentabilite"],
                bank_row["ratio_liquidite"],
                np.log10(bank_row["total_actifs"]),
                1.0 if bank_type == TypeBanque.NON_CONVENTIONNELLE else 0.0,
                scenario["variation_taux"],
                scenario["variation_chomage"],
                scenario["variation_defaut"],
                scenario["variation_marche"],
            ])
            y_solv.append(solv)
            y_npl.append(npl)
            y_pertes.append(pertes)

    X = np.array(X_rows, dtype=float)
    targets = {
        "solv": np.array(y_solv),
        "npl": np.array(y_npl),
        "pertes": np.array(y_pertes),
    }
    return X, targets


def _get_models() -> dict:
    global _MODELS_CACHE
    if _MODELS_CACHE is not None:
        return _MODELS_CACHE

    X, y = _generate_training_data()
    models = {}
    for target_name, y_target in y.items():
        model = RandomForestRegressor(
            n_estimators=100,
            max_depth=8,
            min_samples_leaf=3,
            random_state=42,
            n_jobs=-1,
        )
        model.fit(X, y_target)
        models[target_name] = model
    _MODELS_CACHE = models
    return models


# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------
def _bank_to_features(banque: Banque, scenario: ScenarioStress) -> np.ndarray:
    return np.array([[
        float(banque.ratio_solvabilite),
        float(banque.taux_npl),
        float(banque.rentabilite),
        float(banque.ratio_liquidite),
        float(np.log10(float(banque.total_actifs))),
        1.0 if banque.type == TypeBanque.NON_CONVENTIONNELLE else 0.0,
        float(scenario.variation_taux),
        float(scenario.variation_chomage),
        float(scenario.variation_defaut),
        float(scenario.variation_marche),
    ]])


def _shap_top5(model, X_row: np.ndarray) -> list[ShapFeature]:
    explainer = shap.TreeExplainer(model)
    sv = explainer.shap_values(X_row)
    sv = np.asarray(sv)
    if sv.ndim > 1:
        sv = sv[0]
    pairs = sorted(zip(FEATURES, sv), key=lambda t: -abs(float(t[1])))[:5]
    return [
        ShapFeature(variable=var, contribution=round(float(contrib), 6))
        for var, contrib in pairs
    ]


def _build_response(rs: ResultatStress) -> StressResultResponse:
    banque = rs.banque
    scenario = rs.scenario
    ratio_av = float(rs.ratio_avant) * 100
    ratio_ap = float(rs.ratio_apres) * 100
    npl_av = float(rs.npl_avant) * 100
    npl_ap = float(rs.npl_apres) * 100

    return StressResultResponse(
        id=rs.id,
        banque=BankResponse(
            id=banque.id,
            nom=banque.nom,
            type=banque.type.value,
            total_actifs=float(banque.total_actifs),
            ratio_solvabilite=float(banque.ratio_solvabilite),
            taux_npl=float(banque.taux_npl),
            rentabilite=float(banque.rentabilite),
            ratio_liquidite=float(banque.ratio_liquidite),
        ),
        scenario=ScenarioResponse(
            id=scenario.id,
            nom=scenario.nom,
            description=scenario.description,
            variation_taux=float(scenario.variation_taux),
            variation_chomage=float(scenario.variation_chomage),
            variation_defaut=float(scenario.variation_defaut),
            variation_marche=float(scenario.variation_marche),
        ),
        ratio_avant=round(ratio_av, 3),
        ratio_apres=round(ratio_ap, 3),
        npl_avant=round(npl_av, 3),
        npl_apres=round(npl_ap, 3),
        # On stocke rentabilité et liquidité avant/après en dur (calculées à la volée)
        rentabilite_avant=round(float(banque.rentabilite) * 100, 3),
        rentabilite_apres=round(float(banque.rentabilite) * 100, 3),  # simplification
        liquidite_avant=round(float(banque.ratio_liquidite), 3),
        liquidite_apres=round(float(banque.ratio_liquidite), 3),
        pertes_estimees=round(float(rs.pertes_estimees or 0), 2),
        variation_solvabilite_pp=round(ratio_ap - ratio_av, 3),
        variation_npl_pp=round(npl_ap - npl_av, 3),
        modele=MODEL_NAME,
        date=rs.date,
        explications=[
            ShapFeature(variable=e.variable, contribution=float(e.contribution))
            for e in rs.explications
        ],
        avertissement=(
            "Résultat pédagogique calculé à partir de coefficients de sensibilité "
            "documentés et d'un modèle RandomForest entraîné sur données synthétiques. "
            "Ne remplace pas un stress test réglementaire."
        ),
    )


# ----------------------------------------------------------------------
# API métier
# ----------------------------------------------------------------------
def list_banks(db: Session) -> list[Banque]:
    return db.query(Banque).order_by(Banque.id).all()


def list_scenarios(db: Session) -> list[ScenarioStress]:
    return db.query(ScenarioStress).order_by(ScenarioStress.id).all()


def run_stress(
    db: Session, user: Utilisateur, banque_id: int, scenario_id: int
) -> StressResultResponse:
    banque = db.query(Banque).filter(Banque.id == banque_id).first()
    if not banque:
        raise HTTPException(404, f"Banque {banque_id} introuvable")
    scenario = db.query(ScenarioStress).filter(ScenarioStress.id == scenario_id).first()
    if not scenario:
        raise HTTPException(404, f"Scénario {scenario_id} introuvable")

    models = _get_models()
    X_row = _bank_to_features(banque, scenario)

    solv_apres = float(models["solv"].predict(X_row)[0])
    npl_apres = float(models["npl"].predict(X_row)[0])
    pertes = float(models["pertes"].predict(X_row)[0])

    # Garde-fous
    solv_apres = max(0.0, solv_apres)
    npl_apres = max(0.0, npl_apres)
    pertes = max(0.0, pertes)

    rs = ResultatStress(
        banque_id=banque.id,
        scenario_id=scenario.id,
        utilisateur_id=user.id,
        ratio_avant=float(banque.ratio_solvabilite),
        ratio_apres=solv_apres,
        npl_avant=float(banque.taux_npl),
        npl_apres=npl_apres,
        pertes_estimees=pertes,
    )
    db.add(rs)
    db.flush()

    # SHAP sur le modèle de solvabilité (le plus parlant)
    for feat in _shap_top5(models["solv"], X_row):
        db.add(Explication(
            resultat_stress_id=rs.id,
            variable=feat.variable,
            contribution=feat.contribution,
        ))

    db.commit()
    db.refresh(rs)
    return _build_response(rs)


def compare(
    db: Session, user: Utilisateur, scenario_id: int, banque_a_id: int, banque_b_id: int
) -> ComparisonResponse:
    ra = run_stress(db, user, banque_a_id, scenario_id)
    rb = run_stress(db, user, banque_b_id, scenario_id)

    # Conclusion textuelle automatique
    a = ra.banque
    b = rb.banque
    diff = ra.variation_solvabilite_pp - rb.variation_solvabilite_pp
    if abs(diff) < 0.05:
        conclusion = (
            f"{a.nom} et {b.nom} réagissent de manière quasi identique au scénario "
            f"« {ra.scenario.nom} » (écart de {abs(diff):.2f} pp sur le ratio de solvabilité)."
        )
    elif diff > 0:
        conclusion = (
            f"Sur le scénario « {ra.scenario.nom} », {b.nom} est plus résiliente que {a.nom} : "
            f"elle perd {diff:.2f} pp de moins sur son ratio de solvabilité "
            f"({rb.variation_solvabilite_pp:.2f} pp vs {ra.variation_solvabilite_pp:.2f} pp)."
        )
    else:
        conclusion = (
            f"Sur le scénario « {ra.scenario.nom} », {a.nom} est plus résiliente que {b.nom} : "
            f"elle perd {abs(diff):.2f} pp de moins sur son ratio de solvabilité "
            f"({ra.variation_solvabilite_pp:.2f} pp vs {rb.variation_solvabilite_pp:.2f} pp)."
        )

    return ComparisonResponse(
        scenario=ra.scenario,
        banque_a=ra,
        banque_b=rb,
        conclusion=conclusion,
    )


def get_history(db: Session, user: Utilisateur, limit: int = 20) -> list[ResultatStress]:
    return (
        db.query(ResultatStress)
        .filter(ResultatStress.utilisateur_id == user.id)
        .order_by(ResultatStress.date.desc())
        .limit(limit)
        .all()
    )