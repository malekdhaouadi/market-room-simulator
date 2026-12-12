"""Modele de reponse de crise (option A2) : baisse du ratio de solvabilite sous scenario adverse,
appris sur les resultats officiels banque par banque des stress tests EBA 2021/2023/2025.
Validation : (1) entrainement 2016-2023, test 2025 ; (2) validation croisee "un exercice laisse de cote"."""
import sys, json, numpy as np, pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score
ST, PANEL, OUT = sys.argv[1:4]
st = pd.read_csv(ST)
p = pd.read_csv(PANEL)
p = p[p.bank_type == "conventionnelle"][["bank_id", "year", "npl", "roa", "cost_of_risk", "inflation", "unemployment"]]
start_year = {2016: 2015, 2018: 2017, 2021: 2020, 2023: 2022, 2025: 2024}
st["year"] = st.exercise.map(start_year)
d = st.merge(p, left_on=["lei", "year"], right_on=["bank_id", "year"], how="left")
F = ["start_total_cap", "start_cet1", "npl", "roa", "gdp_shock", "unemp_shock"]
T = "depletion_total_cap"
d = d.dropna(subset=["start_total_cap", "start_cet1", T])
for c in ["npl", "roa"]:
    d[c] = d[c].fillna(d[c].median())
tr, te = d[d.exercise < 2025], d[d.exercise == 2025]
rf = RandomForestRegressor(n_estimators=400, max_depth=5, min_samples_leaf=5, random_state=42).fit(tr[F], tr[T])
lr = LinearRegression().fit(tr[F], tr[T])
res = {"n_train": len(tr), "n_test": len(te), "features": F, "cible": T}
for name, pred in [("naif_moyenne_historique", np.full(len(te), tr[T].mean())), ("regression_lineaire", lr.predict(te[F])), ("random_forest", rf.predict(te[F]))]:
    res[name] = {"MAE": round(mean_absolute_error(te[T], pred), 5), "R2": round(r2_score(te[T], pred), 3), "moyenne_predite": round(float(np.mean(pred)), 4)}
res["moyenne_reelle_test_2025"] = round(float(te[T].mean()), 4)
# modele final entraine sur les 3 exercices
rf_all = RandomForestRegressor(n_estimators=400, max_depth=5, min_samples_leaf=5, random_state=42).fit(d[F], d[T])
res["importance"] = dict(sorted(zip(F, rf_all.feature_importances_.round(3)), key=lambda x: -x[1]))
bnp = d[d.lei == "R0MUWSFPU8MPRO8K5P83"]
res["BNP_reel_vs_predit_test"] = {int(r.exercise): {"reel": round(r[T], 4), "predit_rf_entraine_sans_2025": round(float(rf.predict(r[F].to_frame().T)[0]), 4)} for _, r in bnp.iterrows()}
cv = {}
for ex in sorted(d.exercise.unique()):
    a, b = d[d.exercise != ex], d[d.exercise == ex]
    m = RandomForestRegressor(n_estimators=400, max_depth=5, min_samples_leaf=5, random_state=42).fit(a[F], a[T])
    pr = m.predict(b[F])
    cv[int(ex)] = {"n": len(b), "MAE": round(mean_absolute_error(b[T], pr), 5), "R2": round(r2_score(b[T], pr), 3),
                   "MAE_naif": round(mean_absolute_error(b[T], np.full(len(b), a[T].mean())), 5)}
res["validation_croisee_par_exercice"] = cv
json.dump(res, open(OUT, "w"), indent=2, ensure_ascii=False)
print(json.dumps(res, indent=1, ensure_ascii=False))
import joblib; joblib.dump({"model": rf_all, "features": F}, OUT.replace(".json", ".joblib"))
