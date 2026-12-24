"""Extraction des indicateurs bancaires annuels (decembre) depuis les fichiers EBA tr_oth."""
import glob, os, re
import pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EBA = os.path.join(BASE, "eba")

CODES = {"20140": "cet1_ratio", "20142": "total_capital_ratio", "20138": "trea",
         "20335": "profit_year", "20324": "impairment", "21010": "total_assets",
         "20903": "leverage_exposure", "20905": "leverage_ratio"}

def num(s):
    if pd.isna(s):
        return None
    s = str(s).replace(",", "").strip()
    try:
        return float(s)
    except ValueError:
        return None

rows = []
for f in sorted(glob.glob(os.path.join(EBA, "tr_oth_*.csv"))):
    df = pd.read_csv(f, dtype=str, encoding_errors="ignore")
    df["code"] = df["Item"].str[2:]
    df["amt"] = df["Amount"].map(num)
    df = df[df["Period"].str.endswith("12")]
    # indicateurs simples (lignes sans ventilation)
    simple = df[df["code"].isin(CODES)].copy()
    for col in ["ASSETS_FV", "ASSETS_Stages", "Exposure", "Financial_instruments"]:
        if col in simple:
            simple = simple[simple[col].fillna("0") == "0"]
    simple["var"] = simple["code"].map(CODES)
    rows.append(simple[["LEI_Code", "NSA", "Period", "var", "amt"]])
    # stades IFRS 9 (encours brut au cout amorti par stade) -> NPL approx = stade 3
    if "ASSETS_Stages" in df:
        g = df[df["Label"].str.startswith("Gross carrying amount: Financial assets at amortised cost", na=False)
               & df["Label"].str.contains("Loans and advances", na=False)]
        g = g[g["ASSETS_Stages"].isin(["1", "2", "3"])]
        g = g.assign(var="gross_amortised_stage" + g["ASSETS_Stages"])
        rows.append(g[["LEI_Code", "NSA", "Period", "var", "amt"]])

long = pd.concat(rows).dropna(subset=["amt"])
wide = long.pivot_table(index=["LEI_Code", "NSA", "Period"], columns="var", values="amt", aggfunc="first").reset_index()
wide["year"] = wide["Period"].str[:4].astype(int)
if "gross_amortised_stage3" in wide:
    tot = wide[["gross_amortised_stage1", "gross_amortised_stage2", "gross_amortised_stage3"]].sum(axis=1, min_count=3)
    wide["npl_ratio"] = wide["gross_amortised_stage3"] / tot
out = os.path.join(BASE, "eba_banques_annuel.csv")
wide.sort_values(["LEI_Code", "year"]).to_csv(out, index=False)
print(out, wide.shape)
print(wide.groupby("year").agg(n=("LEI_Code", "nunique"), cet1=("cet1_ratio", "median"), npl=("npl_ratio", "median")))
bnp = wide[wide.LEI_Code == "R0MUWSFPU8MPRO8K5P83"]
print(bnp[["year", "cet1_ratio", "total_capital_ratio", "npl_ratio", "profit_year", "total_assets", "trea"]].to_string())
