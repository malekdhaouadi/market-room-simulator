"""Jeu d'entrainement 'reponse de crise' a partir des resultats officiels des stress tests EBA 2021, 2023 et 2025."""
import sys, pandas as pd
ST2123, ST25, ST1618, OUT = sys.argv[1:5]
a = pd.concat([pd.read_csv(ST2123, dtype={"period": str, "scenario": str}), pd.read_csv(ST1618, dtype={"period": str, "scenario": str})], ignore_index=True)
b = pd.read_csv(ST25, dtype=str)
b = b[b.Item.isin(["2537061", "2537063"])]
b["v"] = pd.to_numeric(b.Amount, errors="coerce")
b = b.pivot_table(index=["Country_code", "LEI_Code", "Period", "Scenario"], columns="Item", values="v").reset_index()
b = pd.DataFrame({"ex": 2025, "country": b.Country_code, "lei": b.LEI_Code, "period": b.Period, "scenario": b.Scenario,
                  "cet1": b["2537061"], "total_cap": b["2537063"]})
d = pd.concat([a, b], ignore_index=True)
# Severite officielle des scenarios adverses (niveau UE, cumul sur 3 ans, communiques EBA/ESRB)
# 2016 : PIB -1,2 % / -1,3 % / +0,7 % => cumul -1,8 % ; chomage adverse 11,6 % en 2018 vs 9,4 % (Eurostat UE28, 2015) => +2,2 pts
# 2018 : PIB -1,2 % / -2,2 % / +0,7 % => cumul -2,7 % ; chomage adverse 9,7 % en 2020 vs 7,6 % (Eurostat UE28, 2017) => +2,1 pts
SEV = {2016: (-0.018, 0.022), 2018: (-0.027, 0.021), 2021: (-0.036, 0.047), 2023: (-0.060, 0.061), 2025: (-0.063, 0.058)}
START = {2016: "201512", 2018: "201712", 2021: "202012", 2023: "202212", 2025: "202412"}
END = {2016: "201812", 2018: "202012", 2021: "202312", 2023: "202512", 2025: "202712"}
rows = []
for (ex, lei), g in d.groupby(["ex", "lei"]):
    s = g[(g.period == START[ex]) & (g.scenario == "1")]
    e_adv = g[(g.period == END[ex]) & (g.scenario == "3")]
    e_base = g[(g.period == END[ex]) & (g.scenario == "2")]
    if s.empty or e_adv.empty:
        continue
    s, e_adv = s.iloc[0], e_adv.iloc[0]
    rows.append({"exercise": ex, "lei": lei, "country": s.country, "start_cet1": s.cet1, "start_total_cap": s.total_cap,
                 "gdp_shock": SEV[ex][0], "unemp_shock": SEV[ex][1],
                 "adverse_end_total_cap": e_adv.total_cap, "adverse_end_cet1": e_adv.cet1,
                 "baseline_end_total_cap": e_base.iloc[0].total_cap if not e_base.empty else None,
                 "depletion_total_cap": e_adv.total_cap - s.total_cap, "depletion_cet1": e_adv.cet1 - s.cet1})
r = pd.DataFrame(rows)
r.to_csv(OUT, index=False)
print(r.groupby("exercise").agg(banques=("lei", "count"), depl_moy=("depletion_cet1", "mean"), depl_med=("depletion_cet1", "median")).round(4))
print(r[r.lei == "R0MUWSFPU8MPRO8K5P83"].round(4).to_string())
