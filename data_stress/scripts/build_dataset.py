"""Construit le jeu de donnees banque x annee (conventionnelles EBA + participatives) relie aux indicateurs macro."""
import json, sys
import pandas as pd

EBA, PART, MACRO, OUT = sys.argv[1:5]

# --- macro Banque mondiale ---
rows = json.load(open(MACRO))[1]
m = pd.DataFrame([{"iso2": r["country"]["id"], "year": int(r["date"]), "ind": r["indicator"]["id"], "v": r["value"]} for r in rows])
m = m.pivot_table(index=["iso2", "year"], columns="ind", values="v").reset_index()
m = m.rename(columns={"NY.GDP.MKTP.KD.ZG": "gdp_growth", "SL.UEM.TOTL.ZS": "unemployment",
                      "FP.CPI.TOTL.ZG": "inflation", "FR.INR.RINR": "real_rate", "FR.INR.LEND": "lending_rate"})
m = m.sort_values(["iso2", "year"])
m["d_unemployment"] = m.groupby("iso2")["unemployment"].diff()
for c in ["gdp_growth", "unemployment", "inflation", "d_unemployment"]:
    m[c] = m[c] / 100.0  # ratios en decimal

# --- banques conventionnelles (EBA) ---
e = pd.read_csv(EBA)
e = pd.DataFrame({"bank_id": e["LEI_Code"], "country": e["NSA"], "year": e["year"],
                  "bank_type": "conventionnelle",
                  "solvency": e["total_capital_ratio"], "cet1": e["cet1_ratio"], "npl": e["npl_ratio"],
                  "total_assets": e["total_assets"], "cost_of_risk": e["impairment"] / e["trea"],
                  "roa": e["profit_year"] / e["total_assets"]})

# --- banques participatives ---
p = pd.read_csv(PART)
p = pd.DataFrame({"bank_id": p["bank"], "country": p["country"], "year": p["year"],
                  "bank_type": "participative", "solvency": p["car"], "cet1": None, "npl": p["npl"],
                  "total_assets": p["total_assets_tl_thousand"], "cost_of_risk": None, "roa": None})

d = pd.concat([e, p], ignore_index=True).sort_values(["bank_id", "year"])
g = d.groupby("bank_id")
d["solvency_prev"] = g["solvency"].shift(1)
d["npl_prev"] = g["npl"].shift(1)
d["year_prev"] = g["year"].shift(1)
d["d_solvency"] = d["solvency"] - d["solvency_prev"]
d["d_npl"] = d["npl"] - d["npl_prev"]
d.loc[d["year"] - d["year_prev"] != 1, ["d_solvency", "d_npl"]] = None  # uniquement annees consecutives
d["asset_growth"] = g["total_assets"].pct_change(fill_method=None)
d.loc[d["year"] - d["year_prev"] != 1, "asset_growth"] = None
d = d.merge(m[["iso2", "year", "gdp_growth", "unemployment", "d_unemployment", "inflation", "real_rate"]],
            left_on=["country", "year"], right_on=["iso2", "year"], how="left").drop(columns=["iso2", "year_prev"])
d.to_csv(OUT, index=False)

print("Observations:", len(d), "| banques:", d.bank_id.nunique())
print(d.groupby("bank_type").agg(obs=("bank_id", "size"), banques=("bank_id", "nunique"),
      solv=("solvency", "count"), npl=("npl", "count"), d_solv=("d_solvency", "count"),
      macro=("gdp_growth", "count")).to_string())
print(d[d.bank_id.isin(["R0MUWSFPU8MPRO8K5P83", "Kuveyt Turk", "KT Bank AG"])][
      ["bank_id", "year", "solvency", "npl", "d_solvency", "gdp_growth", "unemployment", "inflation"]].round(4).to_string())
