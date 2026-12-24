"""Tarification sur données réelles (module Assurance, option B).

Prime commerciale = prime pure / (1 - frais 15 % - marge 10 %), pour tous les produits.

AUTO        freMTPL2 (678 013 contrats RC auto français, OpenML 41214/41215).
            Fréquence annuelle : Gradient Boosting (perte de Poisson).
            Coût moyen d'un sinistre : GLM Gamma.
            Choix issu du banc d'essai sur 25 % de contrats jamais vus (déviance) :
              fréquence  constante 0.4764 / GLM Poisson 0.4563 / Gradient Boosting 0.4463
              coût       constante 1.3757 / GLM Gamma 1.3621 / Gradient Boosting 1.3828
            Franchise : E[(X - d)+] / E[X] mesuré sur les montants réels de freMTPL2sev.
            Prime pure = fréquence x coût moyen x réduction de franchise.
VIE         Assurance temporaire décès, prime annuelle constante :
              P = C x A¹(x:n) / ä(x:n)
              A¹(x:n) = somme_{k<n} v^(k+1) kpx q(x+k)   ä(x:n) = somme_{k<n} v^k kpx
            Table INSEE DEC3 (France), moyenne des années 2023-2025 (provisoires),
            unisexe = moyenne hommes / femmes (tarif sans distinction de sexe, arrêt
            Test-Achats, applicable depuis le 21/12/2012). Taux technique : hypothèse 1 %.
HABITATION  Calibrage marché France Assureurs : fréquence et coût moyen par type de logement
            (2024 : maison 114,8 sinistres pour 1 000 contrats et 2 238 € ; appartement 82,4
            et 1 215 €). Logement non précisé : ensemble du marché 2025 (88,3 pour 1 000,
            7,9 Md€ / 4,2 millions de sinistres). Franchise : hypothèse de coûts exponentiels,
            E[(X - d)+] = E[X] x exp(-d / E[X]).
SANTÉ       Retirée : aucune donnée publique exploitable.

Le sexe n'entre dans aucun tarif (interdit dans l'UE pour la tarification d'assurance).
"""
import csv
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import shap
from fastapi import HTTPException, status

from app.models.enums import TypeAssurance

DATA = Path(__file__).resolve().parent.parent / "data" / "assurance"
FRAIS_PCT = 0.15
MARGE_PCT = 0.10
TAUX_TECHNIQUE = 0.01

HABITATION = {
    "MAISON": {"frequence": 0.1148, "cout_moyen": 2238.0,
               "source": "France Assureurs 2024, maisons individuelles"},
    "APPARTEMENT": {"frequence": 0.0824, "cout_moyen": 1215.0,
                    "source": "France Assureurs 2024, appartements"},
    None: {"frequence": 0.0883, "cout_moyen": 7.9e9 / 4.2e6,
           "source": "France Assureurs 2025, ensemble du marché"},
}

LIBELLES_AUTO = {
    "DrivAge": "Âge du conducteur",
    "BonusMalus": "Bonus-malus",
    "VehPower": "Puissance du véhicule",
    "VehAge": "Âge du véhicule",
    "VehGas": "Carburant",
    "Area": "Zone (densité)",
    "Region": "Région",
}
MODELE_AUTO = "freMTPL2 : fréquence Gradient Boosting (Poisson) x coût GLM Gamma"
MODELE_VIE = "Temporaire décès : table INSEE 2023-2025 unisexe, taux technique 1 %"
MODELE_HABITATION = "Calibrage France Assureurs (fréquence x coût moyen)"

_AUTO: dict | None = None
_MORTALITE: dict[int, float] | None = None


# ----------------------------------------------------------------------
# Chargement des données
# ----------------------------------------------------------------------
def _auto() -> dict:
    global _AUTO
    if _AUTO is None:
        fichier = DATA / "modele_auto.joblib"
        if not fichier.exists():
            raise HTTPException(
                status.HTTP_503_SERVICE_UNAVAILABLE,
                "Modèle auto absent : lancer 7_entrainer_assurance.bat à la racine du projet",
            )
        import joblib
        modele = joblib.load(fichier)
        modele["franchise"] = json.loads((DATA / "franchise_auto.json").read_text(encoding="utf-8"))
        ref = json.loads((DATA / "resultats_auto.json").read_text(encoding="utf-8"))
        modele["defauts"] = {**ref["valeurs_medianes"], **ref["valeurs_frequentes"]}
        modele["modalites"] = ref["modalites"]
        _AUTO = modele
    return _AUTO


def _mortalite() -> dict[int, float]:
    global _MORTALITE
    if _MORTALITE is None:
        with open(DATA / "table_mortalite.csv", encoding="utf-8") as fh:
            _MORTALITE = {int(r["age"]): float(r["qx_unisexe"]) for r in csv.DictReader(fh)}
    return _MORTALITE


def references() -> dict:
    """Valeurs proposées par l'interface pour le formulaire auto."""
    m = _auto()
    return {"modalites": m["modalites"], "defauts": m["defauts"]}


def _eur(x: float) -> str:
    return f"{x:,.0f}".replace(",", "\u00a0")  # espace insécable : pas de coupure de ligne


def _chargement(prime_pure: float) -> tuple[float, float]:
    commerciale = prime_pure / (1.0 - FRAIS_PCT - MARGE_PCT)
    return commerciale, commerciale * MARGE_PCT


# ----------------------------------------------------------------------
# AUTO
# ----------------------------------------------------------------------
def _shap_auto(modele: dict, X: np.ndarray) -> np.ndarray:
    gbm = modele["frequence"]["gradient_boosting"][1]
    try:
        sv = shap.TreeExplainer(gbm).shap_values(X)
    except Exception:
        pre = modele["frequence"]["gradient_boosting"][0]
        fond = pre.transform(modele["fond_shap"])
        sv = shap.Explainer(lambda d: np.log(gbm.predict(d)), fond)(X).values
    return np.asarray(sv)[0]


def prime_auto(age: int, franchise: float, details: dict) -> dict:
    m = _auto()
    d = m["defauts"]
    ligne = {
        "DrivAge": float(min(max(age, 18), 90)),
        "BonusMalus": float(details.get("bonus_malus") or d["BonusMalus"]),
        "VehPower": float(details.get("puissance_vehicule") or d["VehPower"]),
        "VehAge": float(details["age_vehicule"] if details.get("age_vehicule") is not None else d["VehAge"]),
        "VehGas": details.get("carburant") or d["VehGas"],
        "Area": details.get("zone") or d["Area"],
        "Region": details.get("region") or d["Region"],
    }
    row = pd.DataFrame([ligne], columns=m["features"])
    pre_f, gbm_f = m["frequence"]["gradient_boosting"]
    pre_s, glm_s = m["severite"]["glm_gamma"]
    X_f = pre_f.transform(row)
    frequence = float(gbm_f.predict(X_f)[0])          # sinistres par an
    cout = float(glm_s.predict(pre_s.transform(row))[0])

    pts = m["franchise"]["points"]
    grille = [p["franchise"] for p in pts]
    reduction = float(np.interp(franchise, grille, [p["ratio_cout"] for p in pts]))
    part = float(np.interp(franchise, grille, [p["part_sinistres_au_dela"] for p in pts]))

    prime_pure = frequence * cout * reduction
    commerciale, marge = _chargement(prime_pure)
    contribs = _shap_auto(m, X_f)
    shap_top = sorted(zip(m["features"], contribs), key=lambda t: -abs(float(t[1])))[:5]
    return {
        "probabilite_sinistre": 1.0 - math.exp(-frequence * part),   # au moins un sinistre indemnisé
        "severite_estimee": cout,
        "prime_pure": prime_pure,
        "prime_commerciale": commerciale,
        "marge_estimee": marge,
        "shap": [(LIBELLES_AUTO[f], float(c), ligne[f]) for f, c in shap_top],
        "modele": MODELE_AUTO,
        "avertissement": (
            "Tarif RC auto appris sur 678 013 contrats réels (freMTPL2). Fréquence annuelle estimée : "
            f"{frequence:.4f} ; coût moyen d'un sinistre : {_eur(cout)}\u00a0€. Facteurs explicatifs (SHAP) "
            "calculés sur la fréquence. Le sexe n'est pas utilisé. Ne remplace pas un tarif réglementaire."
        ),
    }


# ----------------------------------------------------------------------
# VIE (temporaire décès)
# ----------------------------------------------------------------------
def prime_vie(age: int, capital: float | None, duree_mois: int) -> dict:
    if not capital or capital <= 0:
        raise HTTPException(status.HTTP_400_BAD_REQUEST,
                            "Le capital décès est obligatoire pour un contrat vie")
    q = _mortalite()
    n = max(1, math.ceil(duree_mois / 12))
    v = 1.0 / (1.0 + TAUX_TECHNIQUE)
    survie, A, a = 1.0, 0.0, 0.0
    for k in range(n):
        qx = q.get(age + k, q[max(q)])
        a += v ** k * survie
        A += v ** (k + 1) * survie * qx
        survie *= 1.0 - qx
    prime_pure = capital * A / a
    commerciale, marge = _chargement(prime_pure)
    return {
        "probabilite_sinistre": 1.0 - survie,            # décès pendant la durée du contrat
        "severite_estimee": float(capital),
        "prime_pure": prime_pure,
        "prime_commerciale": commerciale,
        "marge_estimee": marge,
        "shap": [],
        "modele": MODELE_VIE,
        "avertissement": (
            f"Temporaire décès sur {n} an(s) : prime annuelle constante calculée avec la table de "
            "mortalité INSEE (moyenne 2023-2025, hommes et femmes confondus) et un taux technique de 1 %. "
            "Probabilité affichée : décès pendant toute la durée du contrat."
        ),
    }


# ----------------------------------------------------------------------
# HABITATION
# ----------------------------------------------------------------------
def prime_habitation(type_logement: str | None, franchise: float) -> dict:
    p = HABITATION.get(type_logement, HABITATION[None])
    freq, cout = p["frequence"], p["cout_moyen"]
    reduction = math.exp(-franchise / cout)
    prime_pure = freq * cout * reduction
    commerciale, marge = _chargement(prime_pure)
    return {
        "probabilite_sinistre": 1.0 - math.exp(-freq * reduction),
        "severite_estimee": cout,
        "prime_pure": prime_pure,
        "prime_commerciale": commerciale,
        "marge_estimee": marge,
        "shap": [],
        "modele": MODELE_HABITATION,
        "avertissement": (
            f"Tarif calibré sur les statistiques de marché ({p['source']}) : "
            f"{freq * 1000:.1f}".replace(".", ",") + " sinistres pour 1\u00a0000 contrats, "
            f"coût moyen {_eur(cout)}\u00a0€. "
            "Pas de données publiques contrat par contrat en habitation."
        ),
    }


# ----------------------------------------------------------------------
# Point d'entrée
# ----------------------------------------------------------------------
def compute_prime(type_assurance: TypeAssurance, age: int, duree_mois: int = 12,
                  franchise: float = 0.0, details: dict | None = None) -> dict:
    details = details or {}
    if type_assurance == TypeAssurance.AUTO:
        return prime_auto(age, franchise, details)
    if type_assurance == TypeAssurance.VIE:
        return prime_vie(age, details.get("capital_deces"), duree_mois)
    if type_assurance == TypeAssurance.HABITATION:
        return prime_habitation(details.get("type_logement"), franchise)
    raise HTTPException(
        status.HTTP_400_BAD_REQUEST,
        "L'assurance santé a été retirée de Kairo : aucune donnée publique exploitable "
        "ne permet de la tarifer.",
    )
