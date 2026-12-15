"""Lane PX2 (D-RS-PX2-01 3(c)): China's imports of lithography machines (HS 84862031 + 84862039) from the Netherlands and from Japan,
units and USD, by year 2012-2025 and by quarter of 2026 (Jan-Sep), as China's customs report them: 2012-2018 from UN Comtrade's
tariff-line data (research/PX2/data/comtrade_tl_CHN_M_848620_<y>.json, pulled by pull_comtrade_pre2019.py; units are missing in
2015-2017 and the years 2013-2014 have no tariff-line rows), 2019-2026 from trade_data/clean_v2/china_monthly_spliced.parquet
(Comtrade to 2023-12, GACC's portal from 2024-01). Writes research/PX2/data/china_litho_imports_nl_jp.csv.
Run from the repository root: python research/PX2/make_customs_table.py"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "research" / "PX2" / "data"
rows = []
for y in range(2012, 2019):
    j = json.loads((D / f"comtrade_tl_CHN_M_848620_{y}.json").read_text())["data"]
    for r in j:
        if r["partnerCode"] in (528, 392):
            rows.append(dict(partner={528: "NLD", 392: "JPN"}[r["partnerCode"]], period=str(y), hs=r["cmdCode"],
                             units=r["qty"] if r["qtyUnitAbbr"] == "u" else None, usd=r["primaryValue"], src="comtrade_tariffline"))
m = pd.read_parquet(ROOT / "trade_data" / "clean_v2" / "china_monthly_spliced.parquet")
m = m[m.hs_code.isin(["84862031", "84862039"]) & m.partner.isin(["NLD", "JPN"]) & m.flow.astype(str).str.upper().str.startswith("M")]
for _, r in m.iterrows():
    rows.append(dict(partner=r.partner, period=str(r.period), hs=r.hs_code, units=r.qty, usd=r.value_usd, src=r.source))
d = pd.DataFrame(rows)
d["year"] = d.period.str[:4].astype(int)
d["quarter"] = d.apply(lambda r: f"{r.year}Q{(int(r.period[4:6]) - 1) // 3 + 1}" if len(r.period) == 6 else "", axis=1)
out = []
for (p, y), g in d.groupby(["partner", "year"]):
    unit_ok = g.units.notna().all() and not (g.units.fillna(0) == 0).all()
    out.append(dict(partner=p, period=str(y), months=g.period.nunique() if y >= 2019 else 12, units=g.units.sum() if unit_ok else "",
                    usd_m=round(g.usd.sum() / 1e6, 3), source=";".join(sorted(g.src.unique()))))
for (p, q), g in d[d.year == 2026].groupby(["partner", "quarter"]):
    out.append(dict(partner=p, period=q, months=g.period.nunique(), units=g.units.sum(), usd_m=round(g.usd.sum() / 1e6, 3),
                    source=";".join(sorted(g.src.unique()))))
pd.DataFrame(out).to_csv(D / "china_litho_imports_nl_jp.csv", index=False)
print(pd.DataFrame(out).to_string())
