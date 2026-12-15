"""Block RT14 (2026-11-17): China's imports of HS 8486.90 by origin, by quarter and by month, USD m (claim RT14-038).
Read-only on trade_data/clean_v2/china_monthly_spliced.parquet. Run from the repo root:
  PYTHONPATH=. nice -n 10 .venv-uv/bin/python evidence/provenance/hillclimb/rederive/RT14/parts_by_origin.py <output dir>
writes parts_by_origin_q.csv and parts_by_origin_m.csv to <output dir>."""
import pandas as pd, sys
pd.set_option("display.width",250); pd.set_option("display.max_columns",40)
c=pd.read_parquet("trade_data/clean_v2/china_monthly_spliced.parquet")
c=c[c.flow.eq("M")&c.freq.eq("M")&c.hs_code.str.startswith("848690")&c.partner.ne("CHN")].copy()
print(c.columns.tolist()); print(c.period.min(),c.period.max())
c["per"]=c.period.astype(str).str.replace("-","").str[:6]
c["q"]=c.per.str[:4]+"Q"+((c.per.str[4:6].astype(int)-1)//3+1).astype(str)
c["o"]=c.partner.where(c.partner.isin(["NLD","JPN","USA","KOR","TWN","SGP","MYS","DEU"]),"OTH")
t=c.pivot_table(index="q",columns="o",values="value_usd",aggfunc="sum").fillna(0)/1e6
t["ALL"]=t.sum(axis=1)
t.round(1).to_csv(sys.argv[1]+"/parts_by_origin_q.csv")
print(t.round(0).loc["2022Q1":].to_string())
m=c.pivot_table(index="per",columns="o",values="value_usd",aggfunc="sum").fillna(0)/1e6
m["ALL"]=m.sum(axis=1)
m.round(2).to_csv(sys.argv[1]+"/parts_by_origin_m.csv")
print(m.round(0).loc["202401":"202506",["NLD","JPN","USA","DEU","ALL"]].to_string())
