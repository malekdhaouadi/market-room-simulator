"""Stress testing : banques réelles, scénarios officiels EBA et modèle de crise.

Modèle (option A2 + base 2025)
------------------------------
RandomForestRegressor entraîné sur les résultats officiels, banque par banque, des stress tests
EBA 2016, 2018, 2021, 2023 et 2025 (scénarios adverses), plus le scénario de base 2025.
347 réponses observées (283 adverses + 64 base).
Cible : variation du ratio de fonds propres totaux entre le point de départ et la fin du scénario.
Variables : ratio total, CET1, NPL, ROA de départ, choc PIB cumulé, choc chômage cumulé.
Validation (un exercice laissé de côté) : le modèle bat la moyenne naïve sur les 5 exercices.

Chaîne de calcul
----------------
1. Solvabilité après = solvabilité avant + variation prédite par le modèle.
2. NPL après = NPL avant x (1 + 2,0 x hausse du chômage / 4,7 pts).
   Calibrage : stress test EBA 2021, ratio stage 3 de l'échantillon complet passé de 2,1 % à 6,3 %
   (x3) pour une hausse du chômage de 4,7 pts.
3. Pertes = encours de crédits x (NPL après - NPL avant) x LGD 45 % (LGD de référence Bâle).

Limites : le modèle n'a vu que des banques conventionnelles de l'UE. Pour les banques
participatives, les résultats sont une extrapolation (avertissement affiché dans l'interface).
"""
from pathlib import Path

import numpy as np
import pandas as pd
import shap
from fastapi import HTTPException
from sklearn.ensemble import RandomForestRegressor
from sqlalchemy import inspect, text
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

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "stress"
TRAINING_CSV = DATA_DIR / "entrainement_modele_crise.csv"

# Taux de référence BCE du 31/12/2024 : 1 EUR = 36,7372 TRY
TRY_PAR_EUR = 36.7372
LGD = 0.45
NPL_MULTIPLICATEUR = 2.0      # +200 % de NPL ...
NPL_CHOMAGE_REF = 4.7         # ... pour +4,7 pts de chômage (EBA 2021)


def _tl(milliers_tl: float) -> float:
    """Convertit un montant en milliers de TL en euros."""
    return milliers_tl * 1000 / TRY_PAR_EUR


# ----------------------------------------------------------------------
# Banques réelles (données au 31/12/2024)
# Champs de la table : nom, type, total_actifs (EUR), ratio_solvabilite (ratio total),
# taux_npl, rentabilite (ROE), ratio_liquidite (LCR).
# Champs du modèle (hors table) : cet1, roa, encours_credits (EUR), pays, source.
# ----------------------------------------------------------------------
BANQUES_REELLES = [
    {
        "nom": "BNP Paribas",
        "type": TypeBanque.CONVENTIONNELLE,
        "total_actifs": 2_432_822_788_029.0,
        "ratio_solvabilite": 0.1713,
        "taux_npl": 0.0273,
        "rentabilite": 0.109,
        "ratio_liquidite": 1.37,
        "_cet1": 0.1287,
        "_roa": 12_177.24 / 2_432_822.79,
        "_encours_credits": 950_615_595_000.0,
        "_pays": "FR",
        "_source": "EBA transparency exercise 2024 ; résultats annuels 2024 (RoTE 10,9 %, LCR 137 %)",
    },
    {
        "nom": "KT Bank AG",
        "type": TypeBanque.NON_CONVENTIONNELLE,
        "total_actifs": 836_408_000.0,
        "ratio_solvabilite": 0.2216,
        "taux_npl": 0.0214,
        "rentabilite": None,
        "ratio_liquidite": 3.94,
        "_cet1": 0.2214,
        "_roa": None,
        "_encours_credits": None,
        "_pays": "DE",
        "_source": "Offenlegungsbericht 31.12.2024 (ROE non publié)",
    },
    {
        "nom": "Kuveyt Türk",
        "type": TypeBanque.NON_CONVENTIONNELLE,
        "total_actifs": _tl(852_120_403),
        "ratio_solvabilite": 0.2446,
        "taux_npl": 0.0162,
        "rentabilite": 0.532,
        "ratio_liquidite": 2.0891,
        "_cet1": 0.2002,
        "_roa": 34_653_456 / 852_120_403,
        "_encours_credits": _tl(384_235_553),
        "_pays": "TR",
        "_source": "Rapport annuel intégré 2024",
    },
    {
        "nom": "Albaraka Türk",
        "type": TypeBanque.NON_CONVENTIONNELLE,
        "total_actifs": _tl(310_547_961),
        "ratio_solvabilite": 0.1715,
        "taux_npl": 0.0140,
        "rentabilite": 4_310_448 / ((13_387_419 + 18_428_944) / 2),
        "ratio_liquidite": 1.3996,
        "_cet1": 0.1088,
        "_roa": 4_310_448 / 310_547_961,
        "_encours_credits": _tl(148_483_514),
        "_pays": "TR",
        "_source": "Rapport annuel intégré 2024",
    },
    {
        "nom": "Emlak Katılım",
        "type": TypeBanque.NON_CONVENTIONNELLE,
        "total_actifs": _tl(227_741_777),
        "ratio_solvabilite": 0.2333,
        "taux_npl": 0.0091,
        "rentabilite": 0.608,
        "ratio_liquidite": 3.2417,
        "_cet1": 0.1505,
        "_roa": 8_701_000 / 227_741_777,
        "_encours_credits": _tl(116_009_289),
        "_pays": "TR",
        "_source": "Rapport annuel 2024",
    },
    {
        "nom": "Ziraat Katılım",
        "type": TypeBanque.NON_CONVENTIONNELLE,
        "total_actifs": _tl(515_328_000),
        "ratio_solvabilite": 0.2023,
        "taux_npl": 0.0092,
        "rentabilite": 3_452_822 / ((19_832_000 + 22_400_000) / 2),
        "ratio_liquidite": 1.65,
        "_cet1": 0.1021,
        "_roa": 3_452_822 / 515_328_000,
        "_encours_credits": _tl(317_864_000),
        "_pays": "TR",
        "_source": "Rapport annuel intégré 2024 et états non consolidés",
    },
    {
        "nom": "Vakıf Katılım",
        "type": TypeBanque.NON_CONVENTIONNELLE,
        "total_actifs": _tl(402_713_280),
        "ratio_solvabilite": 0.1973,
        "taux_npl": 4_011_868 / 229_380_814,
        "rentabilite": 8_261_074 / ((35_635_776 + 29_210_191) / 2),
        "ratio_liquidite": 2.1017,
        "_cet1": 0.1900,
        "_roa": 8_261_074 / 402_713_280,
        "_encours_credits": _tl(229_380_814),
        "_pays": "TR",
        "_source": "États financiers consolidés 31/12/2024 (KAP)",
    },
]

# ----------------------------------------------------------------------
# Scénarios officiels EBA (chocs cumulés sur 3 ans, niveau UE)
# variation_pib : % ; variation_chomage, variation_taux : points ; variation_marche : %
# variation_defaut : non utilisé (0).
# ----------------------------------------------------------------------
SCENARIOS_EBA = [
    {
        "nom": "EBA 2025 – scénario de base",
        "description": "Scénario de base officiel du stress test EBA 2025 (2025-2027) : "
                       "croissance modérée, chômage stable.",
        "variation_pib": 4.54,
        "variation_chomage": -0.26,
        "variation_taux": 0.47,
        "variation_marche": 0.0,
        "variation_defaut": 0.0,
    },
    {
        "nom": "EBA 2025 – scénario adverse",
        "description": "Scénario adverse officiel du stress test EBA 2025 (2025-2027) : "
                       "tensions géopolitiques, récession sévère, chute des marchés actions.",
        "variation_pib": -6.33,
        "variation_chomage": 5.79,
        "variation_taux": 1.89,
        "variation_marche": -50.4,
        "variation_defaut": 0.0,
    },
    {
        "nom": "EBA 2023 – scénario adverse",
        "description": "Scénario adverse officiel du stress test EBA 2023 (2023-2025) : "
                       "stagflation, forte hausse des taux longs.",
        "variation_pib": -6.0,
        "variation_chomage": 6.1,
        "variation_taux": 3.63,
        "variation_marche": None,
        "variation_defaut": 0.0,
    },
    {
        "nom": "EBA 2021 – scénario adverse",
        "description": "Scénario adverse officiel du stress test EBA 2021 (2021-2023) : "
                       "Covid prolongé, taux bas durablement.",
        "variation_pib": -3.6,
        "variation_chomage": 4.7,
        "variation_taux": -0.02,
        "variation_marche": -50.0,
        "variation_defaut": 0.0,
    },
]

FEATURES = ["start_total_cap", "start_cet1", "npl", "roa", "gdp_shock", "unemp_shock"]
FEATURE_LABELS = {
    "start_total_cap": "Solvabilité de départ",
    "start_cet1": "CET1 de départ",
    "npl": "Taux NPL de départ",
    "roa": "ROA de départ",
    "gdp_shock": "Choc PIB",
    "unemp_shock": "Choc chômage",
}
MODEL_NAME = (
    "RandomForestRegressor(n=400, max_depth=5) entraîné sur les stress tests EBA "
    "2016-2025 (347 réponses banque par banque)"
)

_MODEL_CACHE: dict | None = None


# ----------------------------------------------------------------------
# Seed : supprime les anciennes données fictives puis recrée
# ----------------------------------------------------------------------
def _ensure_pib_column(db: Session) -> None:
    """Ajoute scenario_stress.variation_pib aux bases créées avant cette colonne."""
    cols = {c["name"] for c in inspect(db.get_bind()).get_columns("scenario_stress")}
    if "variation_pib" not in cols:
        db.execute(text("ALTER TABLE scenario_stress ADD COLUMN variation_pib NUMERIC(8, 4)"))
        db.commit()


def _db_fields(bank: dict) -> dict:
    return {k: v for k, v in bank.items() if not k.startswith("_")}


def _bank_meta(nom: str) -> dict | None:
    return next((b for b in BANQUES_REELLES if b["nom"] == nom), None)


def seed_stress_data(db: Session) -> int:
    _ensure_pib_column(db)
    noms_banques = {b["nom"] for b in BANQUES_REELLES}
    noms_scenarios = {s["nom"] for s in SCENARIOS_EBA}
    actuelles_b = {n for (n,) in db.query(Banque.nom).all()}
    actuelles_s = {n for (n,) in db.query(ScenarioStress.nom).all()}
    if actuelles_b == noms_banques and actuelles_s == noms_scenarios:
        return 0

    # Suppression des anciennes données (explications -> résultats -> banques / scénarios)
    db.query(Explication).filter(Explication.resultat_stress_id.isnot(None)).delete(
        synchronize_session=False
    )
    db.query(ResultatStress).delete(synchronize_session=False)
    db.query(Banque).delete(synchronize_session=False)
    db.query(ScenarioStress).delete(synchronize_session=False)
    db.flush()

    for b in BANQUES_REELLES:
        db.add(Banque(**_db_fields(b)))
    for s in SCENARIOS_EBA:
        db.add(ScenarioStress(**s))
    db.commit()
    return len(BANQUES_REELLES) + len(SCENARIOS_EBA)


# ----------------------------------------------------------------------
# Modèle de crise
# ----------------------------------------------------------------------
def _get_model() -> dict:
    global _MODEL_CACHE
    if _MODEL_CACHE is not None:
        return _MODEL_CACHE
    df = pd.read_csv(TRAINING_CSV)
    medians = {c: float(df[c].median()) for c in ("npl", "roa")}
    for c, m in medians.items():
        df[c] = df[c].fillna(m)
    model = RandomForestRegressor(
        n_estimators=400, max_depth=5, min_samples_leaf=5, random_state=42, n_jobs=-1
    )
    model.fit(df[FEATURES], df["depletion"])
    _MODEL_CACHE = {"model": model, "medians": medians, "n": len(df)}
    return _MODEL_CACHE


def _features(banque: Banque, scenario: ScenarioStress, medians: dict) -> pd.DataFrame:
    meta = _bank_meta(banque.nom) or {}
    solv = float(banque.ratio_solvabilite)
    cet1 = meta.get("_cet1") or solv
    roa = meta.get("_roa")
    row = {
        "start_total_cap": solv,
        "start_cet1": float(cet1),
        "npl": float(banque.taux_npl) if banque.taux_npl is not None else medians["npl"],
        "roa": float(roa) if roa is not None else medians["roa"],
        "gdp_shock": float(scenario.variation_pib or 0) / 100,
        "unemp_shock": float(scenario.variation_chomage or 0) / 100,
    }
    return pd.DataFrame([row], columns=FEATURES)


def _npl_apres(npl_avant: float, variation_chomage: float) -> float:
    hausse = max(0.0, variation_chomage)
    return npl_avant * (1 + NPL_MULTIPLICATEUR * hausse / NPL_CHOMAGE_REF)


def _encours(banque: Banque) -> float:
    meta = _bank_meta(banque.nom) or {}
    enc = meta.get("_encours_credits")
    # À défaut d'encours publié : 50 % du total de bilan (moyenne des banques de l'échantillon)
    return float(enc) if enc else 0.5 * float(banque.total_actifs)


def _shap_top5(model, X_row: pd.DataFrame) -> list[ShapFeature]:
    sv = np.asarray(shap.TreeExplainer(model).shap_values(X_row))
    if sv.ndim > 1:
        sv = sv[0]
    pairs = sorted(zip(FEATURES, sv), key=lambda t: -abs(float(t[1])))[:5]
    return [
        ShapFeature(variable=FEATURE_LABELS[v], contribution=round(float(c), 6))
        for v, c in pairs
    ]


def _avertissement(banque: Banque) -> str:
    meta = _bank_meta(banque.nom) or {}
    msg = (
        "Résultat calculé par un modèle appris sur les stress tests officiels de l'EBA "
        "(2016-2025). Ne remplace pas un stress test réglementaire."
    )
    if banque.type == TypeBanque.NON_CONVENTIONNELLE:
        msg += (
            " Banque participative : le modèle n'a été entraîné que sur des banques "
            "conventionnelles de l'UE ; le résultat est une extrapolation."
        )
    if meta.get("_pays") == "TR":
        msg += (
            " Banque turque : le scénario macroéconomique appliqué est celui de l'UE, "
            "et ses ratios (ROE, ROA) sont gonflés par l'inflation turque."
        )
    if meta and not meta.get("_encours_credits"):
        msg += " Encours de crédits non publié : pertes estimées sur 50 % du bilan."
    return msg


def _opt(v):
    return None if v is None else float(v)


def _build_response(rs: ResultatStress) -> StressResultResponse:
    banque = rs.banque
    scenario = rs.scenario
    ratio_av = float(rs.ratio_avant) * 100
    ratio_ap = float(rs.ratio_apres) * 100
    npl_av = float(rs.npl_avant) * 100
    npl_ap = float(rs.npl_apres) * 100
    rent = None if banque.rentabilite is None else round(float(banque.rentabilite) * 100, 3)

    return StressResultResponse(
        id=rs.id,
        banque=BankResponse(
            id=banque.id,
            nom=banque.nom,
            type=banque.type.value,
            total_actifs=float(banque.total_actifs),
            ratio_solvabilite=float(banque.ratio_solvabilite),
            taux_npl=float(banque.taux_npl),
            rentabilite=_opt(banque.rentabilite),
            ratio_liquidite=float(banque.ratio_liquidite),
        ),
        scenario=ScenarioResponse(
            id=scenario.id,
            nom=scenario.nom,
            description=scenario.description,
            variation_pib=_opt(scenario.variation_pib),
            variation_taux=_opt(scenario.variation_taux),
            variation_chomage=_opt(scenario.variation_chomage),
            variation_defaut=_opt(scenario.variation_defaut),
            variation_marche=_opt(scenario.variation_marche),
        ),
        ratio_avant=round(ratio_av, 3),
        ratio_apres=round(ratio_ap, 3),
        npl_avant=round(npl_av, 3),
        npl_apres=round(npl_ap, 3),
        # Rentabilité et liquidité : valeurs réelles 2024, non projetées par le modèle
        rentabilite_avant=rent,
        rentabilite_apres=rent,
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
        avertissement=_avertissement(banque),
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

    m = _get_model()
    X_row = _features(banque, scenario, m["medians"])
    variation = float(m["model"].predict(X_row)[0])

    solv_avant = float(banque.ratio_solvabilite)
    npl_avant = float(banque.taux_npl)
    solv_apres = max(0.0, solv_avant + variation)
    npl_apres = min(1.0, _npl_apres(npl_avant, float(scenario.variation_chomage or 0)))
    pertes = max(0.0, _encours(banque) * (npl_apres - npl_avant) * LGD)

    rs = ResultatStress(
        banque_id=banque.id,
        scenario_id=scenario.id,
        utilisateur_id=user.id,
        ratio_avant=solv_avant,
        ratio_apres=solv_apres,
        npl_avant=npl_avant,
        npl_apres=npl_apres,
        pertes_estimees=pertes,
    )
    db.add(rs)
    db.flush()

    for feat in _shap_top5(m["model"], X_row):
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
            f"Sur le scénario « {ra.scenario.nom} », {a.nom} est plus résiliente que {b.nom} : "
            f"sa solvabilité varie de {ra.variation_solvabilite_pp:.2f} pp "
            f"contre {rb.variation_solvabilite_pp:.2f} pp."
        )
    else:
        conclusion = (
            f"Sur le scénario « {ra.scenario.nom} », {b.nom} est plus résiliente que {a.nom} : "
            f"sa solvabilité varie de {rb.variation_solvabilite_pp:.2f} pp "
            f"contre {ra.variation_solvabilite_pp:.2f} pp."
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
