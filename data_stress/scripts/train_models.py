"""Entrainement et validation des modeles de stress test sur donnees reelles (EBA + banques participatives).
Decisions : 1A annees d'ouverture exclues ; 2A inflation en variable explicative ; 3A lignes incompletes ignorees.
Validation temporelle : entrainement 2016-2021, test 2022-2024."""
import sys, json
import numpy as np, pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score

DATA, OUT = sys.argv[1], sys.argv[2]
d = pd.read_csv(DATA)

OPENING = {"Ziraat Katilim": 2015, "Emlak Katilim": 2019, "Vakif Katilim": 2016}
mask = pd.Series(False, index=d.index)
for b, y0 in OPENING.items():
    mask |= (d.bank_id == b) & (d.year <= y0 + 1)   # annee d'ouverture + premiere variation
d = d[~mask].copy()
d["is_participative"] = (d.bank_type == "participative").astype(int)

FEATURES = ["solvency_prev", "npl_prev", "gdp_growth", "unemployment", "d_unemployment", "inflation", "is_participative"]
TARGETS = {"d_solvency": "Variation de solvabilite (t vs t-1)", "npl": "Taux de NPL (t)"}
TRAIN_MAX, TEST_MIN = 2021, 2022

report = {"exclusions_ouverture": int(mask.sum()), "features": FEATURES, "split": "train<=2021, test>=2022", "targets": {}}
for tgt, label in TARGETS.items():
    feats = [f for f in FEATURES if not (tgt == "npl" and f == "npl_prev")] + (["npl_prev"] if tgt == "npl" else [])
    sub = d.dropna(subset=feats + [tgt])
    # valeurs aberrantes : on ecarte les variations extremes (fusions, recapitalisations) au-dela du 1er/99e centile
    lo, hi = sub[tgt].quantile([0.01, 0.99])
    out_n = int(((sub[tgt] < lo) | (sub[tgt] > hi)).sum())
    sub = sub[(sub[tgt] >= lo) & (sub[tgt] <= hi)]
    tr, te = sub[sub.year <= TRAIN_MAX], sub[sub.year >= TEST_MIN]
    rf = RandomForestRegressor(n_estimators=300, max_depth=8, min_samples_leaf=5, random_state=42, n_jobs=-1)
    rf.fit(tr[feats], tr[tgt])
    lr = LinearRegression().fit(tr[feats], tr[tgt])
    base = np.full(len(te), 0.0) if tgt == "d_solvency" else te["npl_prev"].values  # naive : pas de changement
    res = {"label": label, "n_train": len(tr), "n_test": len(te), "outliers_ecartes": out_n,
           "n_train_participatives": int(tr.is_participative.sum()), "n_test_participatives": int(te.is_participative.sum())}
    for name, pred in [("naif", base), ("regression_lineaire", lr.predict(te[feats])), ("random_forest", rf.predict(te[feats]))]:
        res[name] = {"MAE": round(mean_absolute_error(te[tgt], pred), 5), "R2": round(r2_score(te[tgt], pred), 3)}
        for t, g in te.groupby("bank_type"):
            idx = te.bank_type == t
            res[name]["MAE_" + t] = round(mean_absolute_error(te[tgt][idx], np.asarray(pred)[idx.values]), 5)
    res["importance_rf"] = dict(sorted(zip(feats, rf.feature_importances_.round(3)), key=lambda x: -x[1]))
    res["coef_lineaire"] = dict(zip(feats, lr.coef_.round(4)))
    report["targets"][tgt] = res
json.dump(report, open(OUT, "w"), indent=2, ensure_ascii=False, default=float)
print(json.dumps(report, indent=1, ensure_ascii=False, default=float))
