"""Writes research/PX3/gacc_litho_by_origin.csv (lane PX3, D-RS-PX3-04): China-reported imports of lithography systems
(HS 84862031 + 84862039) by origin and year, USD millions and units, from the project's GACC compilation
(trade_data/clean_v2/gacc_monthly_v2.parquet; hand-downloaded GACC files raw/trade/gacc/gacc_import_A_<year>.csv and
raw/trade_v2/gacc/gacc_Q11/Q12_imp_narrow_A_*). Checks CTS's by-province Tables 36 / 37 (Netherlands origin) against our own series.
Run from the repository root: python research/PX3/make_gacc_litho.py
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
g = pd.read_parquet(ROOT / "trade_data/clean_v2/gacc_monthly_v2.parquet")
s = g[g.hs_code.isin(["84862031", "84862039"]) & (g.flow == "M")].copy()
s["year"] = s.period.astype(str).str[:4]
t = s.groupby(["year", "partner"]).agg(value_usd_m=("value_usd", "sum"), units=("qty", "sum")).reset_index()
t["value_usd_m"] = (t.value_usd_m / 1e6).round(1)
tot = s.groupby("year").agg(value_usd_m=("value_usd", "sum"), units=("qty", "sum")).reset_index().assign(partner="ALL")
tot["value_usd_m"] = (tot.value_usd_m / 1e6).round(1)
out = pd.concat([t[t.partner.isin(["NLD", "JPN"])], tot])[["year", "partner", "value_usd_m", "units"]].sort_values(["year", "partner"])
out["units"] = out.units.astype(int)
out.to_csv(ROOT / "research/PX3/gacc_litho_by_origin.csv", index=False)
print(out.to_string(index=False))
