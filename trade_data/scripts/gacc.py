"""Load hand-downloaded China customs (GACC) files from raw/gacc/ into the tidy schema.

Files come from stats.customs.gov.cn (USD, by month, 8-digit code x partner), exported through a
browser on 2026-10-08 because the portal returns empty tables to scripted queries. They cover
2024-01 to 2026-08, which extends China-reported data past Comtrade's 2024-12 cut-off.
File name gives the flow: gacc_{import|export}_{batch}_{year}.csv. Encoding is GB18030.
"""
from __future__ import annotations

import pandas as pd

from common import CLEAN, RAW

ISO = {"Japan": "JPN", "Netherlands": "NLD", "United States": "USA", "Republic of Korea": "KOR", "Germany": "DEU",
       "Singapore": "SGP", "Malaysia": "MYS", "Mexico": "MEX", "Thailand": "THA", "Viet Nam": "VNM", "Vietnam": "VNM",
       "Hong Kong, China": "HKG", "Hong Kong": "HKG", "Taiwan, China": "TWN", "Taiwan": "TWN", "China": "CHN",
       "India": "IND", "United Kingdom": "GBR", "France": "FRA", "Italy": "ITA", "Belgium": "BEL", "Canada": "CAN"}
UNIT = {"千克": "kg", "台": "u", "个": "u", "块": "u", "千个": "1000u"}


def load() -> pd.DataFrame:
    names = {}  # code -> English name; names contain commas and a mojibake tail, so split by hand
    for line in (RAW / "gacc" / "trading_partner_codes.csv").read_text(encoding="latin-1").splitlines()[1:]:
        code, _, rest = line.partition(",")
        names[code.strip().strip('"')] = rest.split("\xa3")[0].strip().strip(",").strip('"').strip()
    frames = []
    for f in sorted((RAW / "gacc").glob("gacc_*port_*.csv")):
        d = pd.read_csv(f, dtype=str, encoding="gb18030", index_col=False).iloc[:, :10]
        d.columns = ["period", "hs_code", "desc_cn", "partner_code", "partner_cn", "qty", "unit_cn", "qty2", "unit2_cn", "value_usd"]
        d["flow"] = "M" if "_import_" in f.name else "X"
        d["batch"] = f.stem.split("_")[2]
        if len(d) == 10000:  # the portal caps an export at 10,000 rows; the last month in the file is then incomplete
            print(f"{f.name}: hit the 10,000-row cap, dropping partial month {d.period.max()}")
            d = d[d.period < d.period.max()]
        frames.append(d)
    d = pd.concat(frames, ignore_index=True).drop_duplicates()
    for c in ("qty", "qty2", "value_usd"):
        d[c] = pd.to_numeric(d[c].str.replace(",", ""), errors="coerce")
    d["partner_name"] = d.partner_code.map(names).fillna(d.partner_cn)
    d["partner"] = d.partner_name.map(ISO).fillna(d.partner_name)
    # first unit is kg for materials/parts and machines ("台") for 8486.20; second unit is kg when first is not
    kg_first = d.unit_cn.eq("千克")
    return pd.DataFrame({
        "reporter": "CHN", "partner": d.partner, "flow": d.flow, "hs_code": d.hs_code, "hs_level": 8, "period": d.period,
        "freq": "M", "value_usd": d.value_usd, "qty": d.qty, "qty_unit": d.unit_cn.map(UNIT).fillna(d.unit_cn),
        "net_kg": d.qty.where(kg_first, d.qty2.where(d.unit2_cn.eq("千克"))), "source": "gacc_portal",
        "batch": d.batch})


def main():
    t = load()
    t.to_parquet(CLEAN / "gacc.parquet", index=False)
    t.to_csv(CLEAN / "gacc.csv", index=False)
    print(len(t), t.period.min(), t.period.max(), t.qty_unit.value_counts().to_dict())
    # validation against Comtrade's China-reported 2024 months
    c = pd.read_parquet(CLEAN / "comtrade_tl.parquet")
    c = c[(c.reporter == "CHN") & (c.freq == "M") & (c.period >= "202401")]
    g = t[t.period <= "202412"].groupby(["flow", "hs_code"]).value_usd.sum()
    k = c[c.hs_code.isin(t.hs_code.unique())].groupby(["flow", "hs_code"]).value_usd.sum()
    v = pd.DataFrame({"gacc_2024_usd_m": g / 1e6, "comtrade_2024_usd_m": k / 1e6}).dropna()
    v["diff_pct"] = 100 * (v.gacc_2024_usd_m / v.comtrade_2024_usd_m - 1)
    v.to_csv(CLEAN / "gacc_vs_comtrade_2024.csv")
    print(v.round(2).to_string())
    print(sorted(set(t.partner[t.partner.str.len() != 3]))[:15])


if __name__ == "__main__":
    main()
