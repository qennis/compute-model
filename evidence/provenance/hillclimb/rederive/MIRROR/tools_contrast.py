"""Block MIRROR: the same transit test for whole tools (HS 8486.20), US origin, as a contrast to parts.
Run: nice -n 10 .venv-uv/bin/python -I docs/hillclimb/rederive/MIRROR/tools_contrast.py (cwd = repo root)"""
from pathlib import Path
import pandas as pd
CL = Path.cwd() / "trade_data" / "clean_v2"
OUT = Path.cwd() / "docs" / "hillclimb" / "rederive" / "MIRROR" / "out"
WIN = {"B19": ("201901", "201912"), "B": ("202110", "202209"), "P1": ("202210", "202309"), "P2": ("202310", "202411"),
       "P3": ("202412", "202511"), "P4": ("202512", "202608")}
c = pd.read_parquet(CL / "china_monthly_spliced.parquet")
u = pd.read_parquet(CL / "census_us_v2.parquet")
rows = []
for fam in ("848620", "848690"):
    cm = c[c.flow.eq("M") & c.freq.eq("M") & c.partner.eq("USA") & c.hs_code.str.startswith(fam)]
    ux = u[u.flow.eq("X") & u.partner.eq("CHN") & u.hs_code.str.startswith(fam)]
    for k, (a, b) in WIN.items():
        n = (int(b[:4]) - int(a[:4])) * 12 + int(b[4:]) - int(a[4:]) + 1
        m = cm[cm.period.between(a, b)].value_usd.sum() / n * 12 / 1e6
        x = ux[ux.period.between(a, b)].value_usd.sum() / n * 12 / 1e6
        rows.append({"fam": fam, "w": k, "cn_m_us_origin": m, "us_x_to_cn": x, "indirect_share": (m - 1.05 * x) / m})
t = pd.DataFrame(rows)
print(t.round(3).to_string(index=False))
t.round(4).to_csv(OUT / "tools_vs_parts_transit.csv", index=False)
