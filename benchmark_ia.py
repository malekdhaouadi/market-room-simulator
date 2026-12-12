"""Banc d'essai des modèles de prédiction de direction (erreur 4, option 4B).

Compare 4 modèles en validation glissante (5 périodes successives, TimeSeriesSplit) :
  - naïf : prédit toujours la classe majoritaire de la période d'entraînement
  - régression logistique (variables standardisées)
  - Random Forest (paramètres actuels de Kairo : 200 arbres, profondeur 6)
  - Gradient Boosting (HistGradientBoosting)
Deux cibles : hausse à J+1 (cible actuelle) et hausse à J+5.
Données : 5 ans de cours journaliers Yahoo Finance, mêmes variables que Kairo.

Sorties (dossier benchmark_ia) :
  resultats_detail.csv  : une ligne par actif x cible x modèle x période
  resume.json           : moyennes par cible et modèle
Usage : python benchmark_ia.py            (données Yahoo)
        python benchmark_ia.py --simule   (données simulées, pour tester le script)
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, roc_auc_score
from sklearn.model_selection import TimeSeriesSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

SYMBOLES = [
    "MC.PA", "RMS.PA", "TTE.PA", "OR.PA", "SAN.PA", "AIR.PA", "BNP.PA", "ACA.PA",
    "GLE.PA", "CS.PA", "AAPL", "MSFT", "EWQ", "TLT", "IBGL.AS",
]
FEATURES = ["ret_1", "ret_5", "ret_10", "ma5_ratio", "ma20_ratio", "rsi_14", "vol_20", "volume_ratio"]
HORIZONS = {"J+1": 1, "J+5": 5}
N_PERIODES = 5
OUT = Path(__file__).resolve().parent / "benchmark_ia"


def features(df: pd.DataFrame) -> pd.DataFrame:
    """Même construction que app/services/ai.py."""
    df = df.copy()
    df["ret_1"] = df["close"].pct_change(1)
    df["ret_5"] = df["close"].pct_change(5)
    df["ret_10"] = df["close"].pct_change(10)
    df["ma5_ratio"] = df["close"] / df["close"].rolling(5).mean() - 1
    df["ma20_ratio"] = df["close"] / df["close"].rolling(20).mean() - 1
    delta = df["close"].diff()
    gain = delta.where(delta > 0, 0).rolling(14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
    df["rsi_14"] = 100 - 100 / (1 + gain / loss.replace(0, np.nan))
    df["vol_20"] = df["ret_1"].rolling(20).std()
    df["volume_ratio"] = df["volume"] / df["volume"].rolling(20).mean().replace(0, np.nan)
    return df


def modeles() -> dict:
    return {
        "regression_logistique": make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)),
        "random_forest": RandomForestClassifier(
            n_estimators=200, max_depth=6, min_samples_leaf=5, random_state=42, n_jobs=-1),
        "gradient_boosting": HistGradientBoostingClassifier(
            max_depth=3, learning_rate=0.05, max_iter=200, random_state=42),
    }


def charger(symbole: str, simule: bool) -> pd.DataFrame | None:
    if simule:
        rng = np.random.default_rng(abs(hash(symbole)) % 2**32)
        n = 1250
        close = 100 * np.exp(np.cumsum(rng.normal(0.0003, 0.015, n)))
        return pd.DataFrame({"close": close, "volume": rng.integers(1e5, 1e6, n)},
                            index=pd.bdate_range("2021-12-01", periods=n))
    import yfinance as yf
    for _ in range(3):
        try:
            h = yf.Ticker(symbole).history(period="5y")
            if h is not None and not h.empty:
                return pd.DataFrame({"close": h["Close"], "volume": h["Volume"]}).dropna()
        except Exception as exc:  # réseau
            print(f"  nouvel essai {symbole} : {exc}")
    return None


def main() -> None:
    simule = "--simule" in sys.argv
    OUT.mkdir(exist_ok=True)
    lignes = []
    for symbole in SYMBOLES:
        brut = charger(symbole, simule)
        if brut is None or len(brut) < 300:
            print(f"{symbole} : données indisponibles, ignoré")
            continue
        base = features(brut)
        print(f"{symbole} : {len(base)} jours")
        for cible, h in HORIZONS.items():
            df = base.copy()
            futur = df["close"].shift(-h)
            df["target"] = (futur > df["close"]).astype(float)
            df.loc[futur.isna(), "target"] = np.nan          # lendemain inconnu : exclu
            df = df.dropna(subset=FEATURES + ["target"])
            X, y = df[FEATURES].astype(float).values, df["target"].astype(int).values
            # écart de h jours entre entraînement et test : pas de chevauchement des cibles
            tss = TimeSeriesSplit(n_splits=N_PERIODES, gap=h)
            for periode, (tr, te) in enumerate(tss.split(X), start=1):
                maj = int(y[tr].mean() >= 0.5)
                pred_naif = np.full(len(te), maj)
                lignes.append({"actif": symbole, "cible": cible, "modele": "naif", "periode": periode,
                               "n_test": len(te), "accuracy": accuracy_score(y[te], pred_naif),
                               "auc": 0.5})
                for nom, m in modeles().items():
                    m.fit(X[tr], y[tr])
                    proba = m.predict_proba(X[te])[:, 1]
                    auc = roc_auc_score(y[te], proba) if len(set(y[te])) > 1 else np.nan
                    lignes.append({"actif": symbole, "cible": cible, "modele": nom, "periode": periode,
                                   "n_test": len(te),
                                   "accuracy": accuracy_score(y[te], (proba >= 0.5).astype(int)),
                                   "auc": auc})
    det = pd.DataFrame(lignes)
    det.to_csv(OUT / "resultats_detail.csv", index=False)

    # Résumé : moyenne par cible et modèle + nombre d'actifs où le modèle bat le naïf
    par_actif = det.groupby(["cible", "modele", "actif"])["accuracy"].mean().unstack("modele")
    resume = {"source": "simulée" if simule else "Yahoo Finance 5 ans", "n_actifs": int(det.actif.nunique()),
              "periodes": N_PERIODES, "cibles": {}}
    for cible in HORIZONS:
        pa = par_actif.loc[cible]
        bloc = {}
        for nom in ["naif", "regression_logistique", "random_forest", "gradient_boosting"]:
            d = det[(det.cible == cible) & (det.modele == nom)]
            bloc[nom] = {
                "accuracy_moyenne": round(float(d.accuracy.mean()), 4),
                "auc_moyenne": round(float(d.auc.mean()), 4),
                "actifs_ou_bat_le_naif": None if nom == "naif" else int((pa[nom] > pa["naif"]).sum()),
            }
        resume["cibles"][cible] = bloc
    (OUT / "resume.json").write_text(json.dumps(resume, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(resume, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
