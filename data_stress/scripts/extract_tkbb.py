"""Extraction des etats financiers par banque participative turque (rapports annuels TKBB)."""
import os, re, subprocess
import pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TK = os.path.join(BASE, "tkbb")
BANKS = {"ALBARAKA": "Albaraka Turk", "KUVEYT": "Kuveyt Turk", "FINANS KATILIM": "Turkiye Finans",
         "FİNANS KATILIM": "Turkiye Finans", "VAKIF": "Vakif Katilim", "ZIRAAT": "Ziraat Katilim",
         "ZİRAAT": "Ziraat Katilim", "EMLAK": "Emlak Katilim", "ASYA": "Asya Katilim",
         "HAYAT": "Hayat Finans", "T.O.M.": "TOM Katilim", "DÜNYA": "Dunya Katilim"}
NUM = re.compile(r"-?\(?\d{1,3}(?:[.,]\d{3})+\)?|-?\d+")

def nums(line):
    out = []
    for t in NUM.findall(line):
        neg = t.startswith("(") or t.startswith("-")
        v = re.sub(r"[^\d]", "", t)
        if v:
            out.append(-float(v) if neg else float(v))
    return out

def bank_of(line):
    u = line.upper()
    for k, v in BANKS.items():
        if k in u:
            return v
    return None

rows = []
for f in sorted(os.listdir(TK)):
    m = re.match(r"TKBB_(\d{4})\.pdf", f)
    if not m:
        continue
    year = int(m.group(1))
    txt = subprocess.run(["pdftotext", "-layout", os.path.join(TK, f), "-"], capture_output=True, text=True).stdout
    lines = txt.splitlines()
    # debut de bloc : en-tete "<BANQUE> ... BALANCE SHEET"
    starts = [(i, bank_of(l)) for i, l in enumerate(lines)
              if re.search(r"balance sheet", l, re.I) and bank_of(l) and "OFF" not in l.upper()]
    seen = {}
    for i, b in starts:
        if b not in seen:
            seen[b] = i
    order = sorted(seen.items(), key=lambda x: x[1])
    for k, (b, i0) in enumerate(order):
        i1 = order[k + 1][1] if k + 1 < len(order) else min(len(lines), i0 + 400)
        blk = lines[i0:i1]
        def grab(pattern):
            vals = []
            for l in blk:
                if re.search(pattern, l, re.I):
                    n = [x for x in nums(l) if abs(x) >= 1000]
                    if n:
                        vals.append(n[-1])
            return vals
        ta = grab(r"TOTAL ASSETS")
        eq = grab(r"SHAREHOLDERS.?\s*EQUITY|TOTAL EQUITY")
        ni = grab(r"NET INCOME|NET PERIOD PROFIT|NET PROFIT/LOSS|NET PROFIT \(LOSS\)|PERIOD NET PROFIT")
        pv = grab(r"EXPECTED (CREDIT )?LOSS(ES)? PROVISION|PROVISION FOR (LOAN|NON-PERFORMING)|LOAN LOSS")
        for idx, yr in ((0, year), (1, year - 1)):
            rows.append({"bank": b, "year": yr, "source_report": year,
                         "total_assets": ta[idx] if len(ta) > idx else None,
                         "equity": eq[idx] if len(eq) > idx else None,
                         "net_income": ni[idx] if len(ni) > idx else None,
                         "provisions": pv[idx] if len(pv) > idx else None})
df = pd.DataFrame(rows)
# priorite au rapport de l'annee meme, sinon chiffre "annee precedente" du rapport suivant
df = df.sort_values(["bank", "year", "source_report"]).copy()
df["prio"] = (df["source_report"] != df["year"]).astype(int)
best = df.dropna(subset=["total_assets"]).sort_values(["bank", "year", "prio"]).drop_duplicates(["bank", "year"])
best["equity_to_assets"] = best["equity"] / best["total_assets"]
best["roa"] = best["net_income"] / best["total_assets"]
best["cost_of_risk"] = best["provisions"].abs() / best["total_assets"]
out = os.path.join(BASE, "tkbb_banques_annuel.csv")
best.drop(columns="prio").to_csv(out, index=False)
print(out, best.shape)
print(best[["bank", "year", "total_assets", "equity", "net_income", "provisions", "equity_to_assets", "roa", "cost_of_risk"]].to_string())
