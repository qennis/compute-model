"""LU (023/024, leak_units): China-reported imports of Dutch-origin lithography machines (HS 84862031 + 84862039, always summed:
the mid-2023 reclassification, trade_data/HS_MAPPING.md) around the Dutch licence requirement on the NXT:1970i/1980i class (in force
7 Sep 2024). Units (total and by line) and value by 12-month window, both window alignments, and the pre-surge bases. No unit-value or
implied-immersion reading (main's 027, Quinn: average unit value cannot separate mix from price). Reads trade_data/clean_v2/china_monthly_spliced.parquet (Comtrade tariff line to 2024-12, GACC portal from 2025-01).
usage (cwd = repo root): python evidence/provenance/hillclimb/rederive/LU/leak_units_customs.py"""
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
d = pd.read_parquet("trade_data/clean_v2/china_monthly_spliced.parquet")
m = d[(d.reporter == "CHN") & (d.partner == "NLD") & (d.flow == "M") & (d.freq == "M") & d.hs_code.isin(["84862031", "84862039"])]
p = m.groupby("period").agg(units=("qty", "sum"), usd_m=("value_usd", lambda s: s.sum() / 1e6),
                            src=("source", lambda s: ",".join(sorted(set(s)))))
for line in ("84862031", "84862039"):
    p[f"units_{line}"] = m[m.hs_code == line].groupby("period").qty.sum().reindex(p.index).fillna(0).to_numpy()
p.index = pd.PeriodIndex(pd.to_datetime(p.index, format="%Y%m"), freq="M")
p.loc[p.index >= pd.Period("2023-01", "M")].to_csv(HERE / "nl_litho_monthly.csv", index_label="month", float_format="%.3f")
rows = []
for start in ("2023-09", "2023-10"):
    s = pd.Period(start, "M")
    w = [p.loc[s + 12 * k: s + 12 * k + 11] for k in range(3)]
    for k, x in enumerate(w):
        r = dict(alignment=f"{s.strftime('%b')}-{(s + 11).strftime('%b')}", window=["pre-licence (base)", "post year 1", "post year 2"][k],
                 months=f"{x.index[0]}..{x.index[-1]}", n_months=len(x), units=x.units.sum(), units_84862031=x.units_84862031.sum(),
                 units_84862039=x.units_84862039.sum(), usd_m=round(x.usd_m.sum(), 1))
        rows.append(r)
W = pd.DataFrame(rows)
for col in ["units", "units_84862031", "units_84862039", "usd_m"]:
    W[f"kept_{col}"] = (W[col] / W.groupby("alignment")[col].transform("first")).round(3)
W.to_csv(HERE / "nl_litho_windows.csv", index=False)
Y = p.groupby(p.index.year).agg(n_months=("units", "size"), units=("units", "sum"), usd_m=("usd_m", "sum")).round(1)
Y.to_csv(HERE / "nl_litho_calendar_years.csv", index_label="year")
pd.set_option("display.width", 250)
print(W.to_string(index=False)); print(Y.to_string())
