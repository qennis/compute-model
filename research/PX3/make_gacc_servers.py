"""Writes research/PX3/gacc_servers_by_origin.csv (lane PX3, D-RS-PX3-01): China-reported imports of servers (HS 8471.50 and
8471.80, every 8-digit line; and 8471.50.40 alone) by origin and half-year, from the project's GACC compilation
(trade_data/clean_v2/gacc_monthly_v2.parquet, built by trade_data/scripts/gacc_v2.py from the hand-downloaded GACC files
raw/trade_v2/gacc/gacc_Q09_imp_compute_items14-16_2025.csv and gacc_Q10_..._2026.csv). USD millions. Periods: 2025H1, 2025Q3,
2025Q4, 2026H1, 2026Q3 (the series ends 2026-09). The independent primary behind IFP's Appendix 6 reading (RWEBRE-019).
Run from the repository root: python research/PX3/make_gacc_servers.py
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
g = pd.read_parquet(ROOT / "trade_data/clean_v2/gacc_monthly_v2.parquet")
s = g[g.hs_code.astype(str).str.startswith("8471") & (g.flow == "M")].copy()
p = s.period.astype(int)
m = p % 100
s["half"] = (p // 100).astype(str) + m.map(lambda x: "H1" if x <= 6 else ("Q3" if x <= 9 else "Q4"))
out = []
for name, codes in [("8471.50+8471.80 (all lines)", None), ("8471.50.40", ["84715040"])]:
    x = s if codes is None else s[s.hs_code.isin(codes)]
    t = x.groupby(["partner", "half"]).value_usd.sum().unstack("half").fillna(0) / 1e6
    t.loc["ALL"] = t.sum()
    for partner in ["MYS", "SGP", "THA", "VNM", "TWN", "MEX", "ALL"]:
        r = t.loc[partner]
        out.append(dict(hs=name, origin=partner, **{k: round(float(r.get(k, 0)), 1) for k in
                                                    ["2025H1", "2025Q3", "2025Q4", "2026H1", "2026Q3"]},
                        change_H1_2025_to_H1_2026=round(float(r["2026H1"] / r["2025H1"] - 1), 3)))
    a = t.loc[["MYS", "SGP"]].sum()
    out.append(dict(hs=name, origin="MYS+SGP", **{k: round(float(a.get(k, 0)), 1) for k in
                                                   ["2025H1", "2025Q3", "2025Q4", "2026H1", "2026Q3"]},
                    change_H1_2025_to_H1_2026=round(float(a["2026H1"] / a["2025H1"] - 1), 3)))
pd.DataFrame(out).to_csv(ROOT / "research/PX3/gacc_servers_by_origin.csv", index=False)

# D-RS-PX3-05 (Fable's check of PX3): a second table, like for like on both line sets. "8471.50" is IFP's line set (the four
# 8-digit lines 84715010/20/40/90; it reproduces IFP's -80.7% Malaysia and -83.1% Singapore, RWEBRE-019); "8471.50+8471.80" adds
# 8471.80 (other units of automatic data-processing machines), which IFP's series does not hold. Every origin and aggregate
# gets H1-on-H1 (2025H1 -> 2026H1) and Q3-on-Q3 (2025Q3 -> 2026Q3). GACC's partner for imports is the country of origin, not
# the shipping route. Writes research/PX3/gacc_servers_by_origin_v2.csv; the first table above is kept unchanged (PX3-NF-001..005).
PERIODS = ["2025H1", "2025Q3", "2025Q4", "2026H1", "2026Q3"]
out2 = []
for name, keep in [("8471.50", lambda c: c.str.startswith("847150")),
                   ("8471.50+8471.80", lambda c: c.str[:6].isin(["847150", "847180"]))]:
    x = s[keep(s.hs_code.astype(str))]
    t = x.groupby(["partner", "half"]).value_usd.sum().unstack("half").fillna(0) / 1e6
    t.loc["ALL"] = t.sum()
    for agg in (["MYS", "SGP"], ["MYS", "SGP", "THA"], ["MYS", "SGP", "THA", "MEX"]):
        t.loc["+".join(agg)] = t.loc[agg].sum()
    for partner in ["MYS", "SGP", "THA", "VNM", "TWN", "MEX", "CHN", "MYS+SGP", "MYS+SGP+THA", "MYS+SGP+THA+MEX", "ALL"]:
        r = t.loc[partner]
        out2.append(dict(lines=name, origin=partner, **{k: round(float(r.get(k, 0)), 1) for k in PERIODS},
                         h1_on_h1=round(float(r["2026H1"] / r["2025H1"] - 1), 3),
                         q3_on_q3=round(float(r["2026Q3"] / r["2025Q3"] - 1), 3)))
pd.DataFrame(out2).to_csv(ROOT / "research/PX3/gacc_servers_by_origin_v2.csv", index=False)
