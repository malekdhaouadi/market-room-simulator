"""Module Assurance : données réelles et entraînement des modèles (option B).

AUTO  : freMTPL2 (OpenML 41214 + 41215), 677 991 contrats RC auto français observés sur un an.
        Fréquence : GLM de Poisson contre Gradient Boosting (perte de Poisson), pondérés par l'exposition.
        Sévérité  : GLM Gamma contre Gradient Boosting (perte Gamma), pondérés par le nombre de sinistres.
        Comparaison sur 25 % de contrats jamais vus (déviance moyenne, plus bas = meilleur).
        Franchise : réduction empirique E[(X - d)+] / E[X] mesurée sur les vrais montants de sinistres.
VIE   : télécharge la table des quotients de mortalité INSEE (DEC3, 2026).

Sorties dans backend/app/data/assurance/ :
  modele_auto.joblib, resultats_auto.json, franchise_auto.json, insee_quotients_mortalite.xlsx
Usage : python entrainer_assurance.py
"""
import json
import urllib.request
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.datasets import fetch_openml
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import GammaRegressor, PoissonRegressor
from sklearn.metrics import mean_gamma_deviance, mean_poisson_deviance
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import FunctionTransformer, KBinsDiscretizer, OneHotEncoder, OrdinalEncoder

RACINE = Path(__file__).resolve().parent
OUT = RACINE / "backend" / "app" / "data" / "assurance"
CACHE = OUT / "openml_cache"
INSEE_URL = "https://www.insee.fr/fr/statistiques/fichier/8999019/3_Quotients_mortalite.xlsx"

NUM = ["DrivAge", "BonusMalus", "VehPower", "VehAge"]
CAT = ["VehGas", "Area", "Region"]
FEATURES = NUM + CAT


def charger_fremtpl2() -> tuple[pd.DataFrame, pd.Series]:
    print("Téléchargement de freMTPL2 (OpenML, environ 30 Mo la première fois)...")
    freq = fetch_openml(data_id=41214, as_frame=True, data_home=str(CACHE), parser="auto").frame
    sev = fetch_openml(data_id=41215, as_frame=True, data_home=str(CACHE), parser="auto").frame
    freq["IDpol"] = freq["IDpol"].astype(int)
    sev["IDpol"] = sev["IDpol"].astype(int)

    # Montants individuels : écrêtés au 99,9e centile (les sinistres graves se traitent à part)
    plafond = float(sev["ClaimAmount"].quantile(0.999))
    sev["ClaimAmount"] = sev["ClaimAmount"].clip(upper=plafond)

    agg = sev.groupby("IDpol")["ClaimAmount"].agg(["sum", "count"])
    df = freq.set_index("IDpol").join(agg, how="left").fillna({"sum": 0.0, "count": 0})
    # Nettoyage standard (Noll, Salzmann et Wüthrich 2018 ; exemple scikit-learn)
    df["ClaimNb"] = df["count"].clip(upper=4)          # nombre de sinistres réellement chiffrés
    df["Exposure"] = df["Exposure"].clip(upper=1.0)
    df["DrivAge"] = df["DrivAge"].clip(upper=90)
    df["VehAge"] = df["VehAge"].clip(upper=20)
    df["VehPower"] = df["VehPower"].clip(upper=12)
    df["BonusMalus"] = df["BonusMalus"].clip(upper=150)
    df["ClaimAmount"] = df["sum"]
    for c in CAT:
        df[c] = df[c].astype(str).str.strip("'")
    print(f"  {len(df):,} contrats, {int(df.ClaimNb.sum()):,} sinistres, plafond {plafond:,.0f} €")
    return df.reset_index(), sev["ClaimAmount"]


def preproc_glm() -> ColumnTransformer:
    return ColumnTransformer([
        ("bins", KBinsDiscretizer(n_bins=10, encode="onehot", strategy="quantile", subsample=None),
         ["DrivAge", "VehAge", "VehPower"]),
        ("bm", FunctionTransformer(np.log), ["BonusMalus"]),
        ("cat", OneHotEncoder(handle_unknown="ignore"), CAT),
    ], sparse_threshold=0)


def preproc_gbm() -> ColumnTransformer:
    return ColumnTransformer([
        ("num", "passthrough", NUM),
        ("cat", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1), CAT),
    ])


def evaluer(nom, y, pred, w, deviance) -> dict:
    return {"modele": nom,
            "deviance": round(float(deviance(y, pred, sample_weight=w)), 5),
            "ratio_predit_observe": round(float(np.sum(pred * w) / np.sum(y * w)), 4)}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    df, montants = charger_fremtpl2()
    train, test = train_test_split(df, test_size=0.25, random_state=0)

    # ---------------- Fréquence ----------------
    print("Fréquence : GLM de Poisson...")
    y_tr, w_tr = train.ClaimNb / train.Exposure, train.Exposure
    y_te, w_te = test.ClaimNb / test.Exposure, test.Exposure
    pre_f_glm = preproc_glm().fit(train[FEATURES])
    glm_f = PoissonRegressor(alpha=1e-4, solver="newton-cholesky", max_iter=300)
    glm_f.fit(pre_f_glm.transform(train[FEATURES]), y_tr, sample_weight=w_tr)
    print("Fréquence : Gradient Boosting (perte de Poisson)...")
    pre_f_gbm = preproc_gbm().fit(train[FEATURES])
    gbm_f = HistGradientBoostingRegressor(loss="poisson", max_leaf_nodes=64, learning_rate=0.05,
                                          max_iter=300, random_state=0)
    gbm_f.fit(pre_f_gbm.transform(train[FEATURES]), y_tr, sample_weight=w_tr)
    freq_moy = float(np.average(y_tr, weights=w_tr))
    res_f = [
        evaluer("constante", y_te, np.full(len(test), freq_moy), w_te, mean_poisson_deviance),
        evaluer("glm_poisson", y_te, glm_f.predict(pre_f_glm.transform(test[FEATURES])), w_te, mean_poisson_deviance),
        evaluer("gradient_boosting", y_te, gbm_f.predict(pre_f_gbm.transform(test[FEATURES])), w_te, mean_poisson_deviance),
    ]

    # ---------------- Sévérité ----------------
    s_tr, s_te = train[train.ClaimNb > 0], test[test.ClaimNb > 0]
    ys_tr, ws_tr = s_tr.ClaimAmount / s_tr.ClaimNb, s_tr.ClaimNb
    ys_te, ws_te = s_te.ClaimAmount / s_te.ClaimNb, s_te.ClaimNb
    print(f"Sévérité : {len(s_tr):,} contrats sinistrés en apprentissage...")
    pre_s_glm = preproc_glm().fit(s_tr[FEATURES])
    glm_s = GammaRegressor(alpha=1e-2, solver="newton-cholesky", max_iter=300)
    glm_s.fit(pre_s_glm.transform(s_tr[FEATURES]), ys_tr, sample_weight=ws_tr)
    pre_s_gbm = preproc_gbm().fit(s_tr[FEATURES])
    gbm_s = HistGradientBoostingRegressor(loss="gamma", max_leaf_nodes=16, learning_rate=0.05,
                                          max_iter=200, random_state=0)
    gbm_s.fit(pre_s_gbm.transform(s_tr[FEATURES]), ys_tr, sample_weight=ws_tr)
    sev_moy = float(np.average(ys_tr, weights=ws_tr))
    res_s = [
        evaluer("constante", ys_te, np.full(len(s_te), sev_moy), ws_te, mean_gamma_deviance),
        evaluer("glm_gamma", ys_te, glm_s.predict(pre_s_glm.transform(s_te[FEATURES])), ws_te, mean_gamma_deviance),
        evaluer("gradient_boosting", ys_te, gbm_s.predict(pre_s_gbm.transform(s_te[FEATURES])), ws_te, mean_gamma_deviance),
    ]

    # ---------------- Franchise (empirique) ----------------
    x = montants.to_numpy(dtype=float)
    grille = [0, 50, 100, 150, 200, 300, 400, 500, 750, 1000, 1500, 2000, 3000, 5000, 7500, 10000]
    franchise = {"source": "freMTPL2sev, montants individuels écrêtés",
                 "points": [{"franchise": d,
                             "ratio_cout": round(float(np.maximum(x - d, 0).mean() / x.mean()), 5),
                             "part_sinistres_au_dela": round(float((x > d).mean()), 5)} for d in grille]}

    # ---------------- Références (valeurs médianes pour l'interface) ----------------
    modalites = {c: sorted(df[c].unique().tolist()) for c in CAT}
    mediane = {c: float(df[c].median()) for c in NUM}
    mode = {c: df[c].mode().iloc[0] for c in CAT}

    joblib.dump({
        "features": FEATURES, "num": NUM, "cat": CAT,
        "frequence": {"glm_poisson": (pre_f_glm, glm_f), "gradient_boosting": (pre_f_gbm, gbm_f)},
        "severite": {"glm_gamma": (pre_s_glm, glm_s), "gradient_boosting": (pre_s_gbm, gbm_s)},
        "freq_moyenne": freq_moy, "sev_moyenne": sev_moy,
        "fond_shap": train[FEATURES].sample(300, random_state=0),
    }, OUT / "modele_auto.joblib", compress=3)
    (OUT / "franchise_auto.json").write_text(json.dumps(franchise, indent=2), encoding="utf-8")
    resultats = {
        "source": "freMTPL2 (OpenML 41214/41215)", "n_contrats": int(len(df)),
        "n_test": int(len(test)), "frequence_moyenne": round(freq_moy, 5),
        "severite_moyenne": round(sev_moy, 2),
        "frequence": res_f, "severite": res_s,
        "modalites": modalites, "valeurs_medianes": mediane, "valeurs_frequentes": mode,
    }
    (OUT / "resultats_auto.json").write_text(json.dumps(resultats, indent=2, ensure_ascii=False),
                                             encoding="utf-8")

    # ---------------- Table INSEE ----------------
    print("Téléchargement de la table de mortalité INSEE...")
    try:
        req = urllib.request.Request(INSEE_URL, headers={"User-Agent": "Mozilla/5.0"})
        (OUT / "insee_quotients_mortalite.xlsx").write_bytes(urllib.request.urlopen(req, timeout=60).read())
        print("  table INSEE enregistrée")
    except Exception as exc:
        print(f"  ÉCHEC du téléchargement INSEE : {exc}")

    print(json.dumps({k: resultats[k] for k in ("n_contrats", "frequence_moyenne", "severite_moyenne",
                                                 "frequence", "severite")}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
