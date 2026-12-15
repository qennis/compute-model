"""Lane PX2 (D-RS-PX2-01 4(iii)): ASML ArF-immersion scanners imported to China by year, from primaries only, and the Chinese-owned
fleet assembled from them. Reads research/PX2/claims_asml.csv (ASML 20-F units and EUR by technology, net sales to China, the
Select Committee's dry / all shares, ECB rates), research/PT/claims_duv.csv (the Select Committee's immersion shares PT-P-102/110/111)
and research/PX2/data/china_litho_imports_nl_jp.csv (China's customs, Dutch origin, HS 84862031 + 84862039). Writes
research/PX2/fleet_derivation.csv (one row per year and route) and prints the assembled totals.

Routes for the ArFi units imported to China (all fabs in China, multinational fabs included):
  S (FY2022-24): ASML ArFi units x the Select Committee's PRC unit share (both grade A).
  C (customs): Dutch-origin units N and value V (USD) split into immersion and dry at ASML's own average selling prices that year
    (EUR per unit by technology x the ECB rate): n = (V - N Pd) / (Pi - Pd). 2026 uses 2025's prices. Calibrated by k = sum S / sum C
    over 2022-24 (the three years both routes cover; it absorbs the CIF margin, used tools in the customs count and China's model mix).
  V (value only, 2015-2017, customs units missing): n = phi V / Pi, phi = the immersion share of the Dutch-origin value, its range the
    route-C values of 2018-2022.
  R (2010-2014, no customs units or value for 2013-14): ASML ArFi units x China's share of ASML's net sales x a, a = the ratio of the
    immersion unit share to the net-sales share in 2018-2022 (route C), its range the years' min and max.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
c = pd.read_csv(ROOT / "research/PX2/claims_asml.csv").set_index("claim_id")["value"]
pt = pd.read_csv(ROOT / "research/PT/claims_duv.csv").set_index("claim_id")["value"]
cu = pd.read_csv(ROOT / "research/PX2/data/china_litho_imports_nl_jp.csv", dtype={"period": str})
cu = cu[cu.partner == "NLD"].set_index("period")
cn_tot = {2010: 4507.938, 2011: 5651.035, 2012: 4731.555, 2013: 5245.326}  # filled below from claim notes
claims = pd.read_csv(ROOT / "research/PX2/claims_asml.csv").set_index("claim_id")
share_sales = {}
for y in range(2010, 2026):
    note = claims.loc[f"PX2-A-CN-{y}", "notes"]
    share_sales[y] = float(note.split("(share ")[1].split(")")[0])
sc_i = {2022: float(pt["PT-P-110"]), 2023: float(pt["PT-P-111"]), 2024: float(pt["PT-P-102"])}


def prices(y):
    y = min(y, 2025)
    fx = c[f"PX2-FX-{y}"]
    return c[f"PX2-A-AE-{y}"] / c[f"PX2-A-AI-{y}"] * fx, c[f"PX2-A-DE-{y}"] / c[f"PX2-A-DU-{y}"] * fx


rows = []
C = {}
for per in [p for p in cu.index if p.isdigit() or "Q" in p]:
    if pd.isna(cu.loc[per, "units"]) or cu.loc[per, "units"] == "":
        continue
    y = int(per[:4])
    if y < 2018 and per != "2012":
        continue
    N, V = float(cu.loc[per, "units"]), float(cu.loc[per, "usd_m"])
    pi, pd_ = prices(y)
    C[per] = (V - N * pd_) / (pi - pd_)
    rows.append(dict(period=per, route="C_raw", value=C[per], N=N, V_usd_m=V, Pi_usd_m=pi, Pd_usd_m=pd_))
S = {y: c[f"PX2-A-AI-{y}"] * sc_i[y] for y in sc_i}
for y, v in S.items():
    rows.append(dict(period=str(y), route="S", value=v))
k = sum(S.values()) / sum(C[str(y)] for y in S)
for per, v in C.items():
    rows.append(dict(period=per, route="C", value=v * k, k=k))
# value-only years
phis = [C[str(y)] * k * prices(y)[0] / float(cu.loc[str(y), "usd_m"]) for y in range(2018, 2023)]
for y in (2015, 2016, 2017):
    V, pi = float(cu.loc[str(y), "usd_m"]), prices(y)[0]
    rows.append(dict(period=str(y), route="V", value=sum(phis) / len(phis) * V / pi, low=min(phis) * V / pi, high=max(phis) * V / pi))
a_s = [C[str(y)] * k / c[f"PX2-A-AI-{y}"] / share_sales[y] for y in range(2018, 2023)]
for y in range(2010, 2015):
    u = c[f"PX2-A-AI-{y}"]
    rows.append(dict(period=str(y), route="R", value=u * share_sales[y] * sum(a_s) / len(a_s), low=u * share_sales[y] * min(a_s), high=u * share_sales[y] * max(a_s)))
d = pd.DataFrame(rows)
d.to_csv(ROOT / "research/PX2/fleet_derivation.csv", index=False, float_format="%.4f")
print(f"k = {k:.4f}; phi {min(phis):.3f}-{max(phis):.3f}; a {min(a_s):.3f}-{max(a_s):.3f}")
print(d.pivot_table(index="period", columns="route", values="value").round(1).to_string())

# ---- assembled: 2026 full year, the Chinese-owned fleet acquired by end-2026 (litho.N_W0's definition: acquired by 2027Q1) --------
# Own share = Chinese-owned / to China, by period: a judgement bounded by the multinational fabs' records (no tool counts exist):
# before 2019 SK hynix Wuxi (DRAM since 2006), Samsung Xi'an (2014), Intel Dalian and TSMC Nanjing (20k wpm 16nm, 2018; PX2-F-002) took
# most immersion tools; 2019-21 Samsung Xi'an phase 2, SK hynix C2F and TSMC Nanjing's 28nm still expanding; from 2022 the multinational
# fabs' expansions were capped by the US rules (Samsung's Xi'an investment paused 2020-23; BIS: no licences to expand, PX2-F-001).
OWN = {"pre2019": (0.25, 0.40, 0.55), "2019-21": (0.55, 0.70, 0.90), "2022-26": (0.90, 0.95, 1.00)}
val = {r.period: r for r in d.itertuples() if r.route in ("C", "S", "V", "R")}
get = lambda per, rt: float(d[(d.period == per) & (d.route == rt)].value.iloc[0])
q = [get(f"2026Q{i}", "C") for i in (1, 2, 3)]
y26 = (sum(q) + min(q), sum(q) + sum(q) / 3, sum(q) + max(q))      # Q4 at the min / mean / max of Q1-Q3
pre = []
for y in range(2010, 2019):
    rt = "C" if str(y) in C and y in (2012, 2018) else ("V" if y in (2015, 2016, 2017) else "R")
    rr = d[(d.period == str(y)) & (d.route == rt)].iloc[0]
    pre.append((rr.get("low", rr.value) if rt != "C" else rr.value, rr.value, rr.get("high", rr.value) if rt != "C" else rr.value))
pre = [tuple(0 if pd.isna(x) else x for x in t) for t in pre]
pre_t = tuple(sum(t[i] for t in pre) for i in range(3))
mid = tuple(sum(get(str(y), "C") for y in (2019, 2020, 2021)) for _ in range(3))
s2224 = sum(S.values())
y25 = get("2025", "C")
to_china = dict(pre2019=pre_t, y2019_21=mid, y2022_24=(s2224,) * 3, y2025=(y25,) * 3, y2026=y26)
lo = pre_t[0] * OWN["pre2019"][0] + mid[0] * OWN["2019-21"][0] + (s2224 + y25 + y26[0]) * OWN["2022-26"][0]
ce = pre_t[1] * OWN["pre2019"][1] + mid[1] * OWN["2019-21"][1] + (s2224 + y25 + y26[1]) * OWN["2022-26"][1]
hi = pre_t[2] * OWN["pre2019"][2] + mid[2] * OWN["2019-21"][2] + (s2224 + y25 + y26[2]) * OWN["2022-26"][2]
ce_up = pre_t[1] * OWN["pre2019"][1] + mid[1] * OWN["2019-21"][1] + (s2224 + y25 + y26[1])   # 2022-26 at 'to China' (the vintage rows' convention)
extra = [dict(period="2026", route="FY", value=y26[1], low=y26[0], high=y26[2]),
         dict(period="2026Q2-Q4", route="FY", value=y26[1] - q[0], low=y26[0] - q[0], high=y26[2] - q[0]),
         dict(period="pre2019", route="to_china", value=pre_t[1], low=pre_t[0], high=pre_t[2]),
         dict(period="2019-2021", route="to_china", value=mid[1]),
         dict(period="2022-2024", route="to_china_S", value=s2224),
         dict(period="N_W0", route="chinese_owned", value=ce, low=lo, high=hi),
         dict(period="N_W0", route="chinese_owned_2022on_to_china", value=ce_up)]
for per, (a, b, cc) in OWN.items():
    extra.append(dict(period=per, route="own_share", value=b, low=a, high=cc))
d = pd.concat([d, pd.DataFrame(extra)], ignore_index=True)
d.to_csv(ROOT / "research/PX2/fleet_derivation.csv", index=False, float_format="%.4f")
print(pd.DataFrame(extra).round(1).to_string())

# ---- D-RS-PX2-04: a CTS cross-check only (it moves no value). Lane PX3's province rows PX3-R-001..004 (restructure/int-px3, 3cfefb1e)
# are CTS Table 37's province split of China's Netherlands-origin lithography imports: the provinces, their values and the Jiangsu split j
# are read from CTS's page (Fable's check of PX3, FAIL 2: regraded C, cts_ifp_relay); only the national totals are our own customs.
# Own share by year = 1 - (Shaanxi + Liaoning + j Jiangsu) / total, j = 1.00 / 0.85 / 0.70, set beside the lane's judgement shares (OWN).
# Read from that commit's claims file (not ingested on this branch).
import re  # noqa: E402

import subprocess  # noqa: E402
from io import StringIO  # noqa: E402

ev = pd.read_csv(StringIO(subprocess.run(["git", "show", "3cfefb1e:research/PX3/claims_rest.csv"], capture_output=True, text=True, cwd=ROOT, check=True).stdout),
                 dtype=str, keep_default_na=False).set_index("claim_id")
PER = [str(y) for y in range(2015, 2026)] + ["2026Q1"]
prov = {}
for eid, name in (("PX3-R-001", "Shaanxi"), ("PX3-R-002", "Liaoning"), ("PX3-R-003", "Jiangsu"), ("PX3-R-004", "China total")):
    qt = ev.loc[eid, "quote"]
    nums = [float(x.replace(",", "")) for x in re.search(re.escape(name) + r" ((?:[\d,]+\.\d ){12})", qt + " ").group(1).split()]
    prov[name] = dict(zip(PER, nums))
own = {}
for per in PER:
    t = prov["China total"][per]
    own[per] = tuple(1 - (prov["Shaanxi"][per] + prov["Liaoning"][per] + j * prov["Jiangsu"][per]) / t for j in (1.0, 0.85, 0.70))
imm = {str(y): get(str(y), "S") if y in (2022, 2023, 2024) else get(str(y), "C") for y in range(2018, 2026)}
imm.update({"2015": get("2015", "V"), "2016": get("2016", "V"), "2017": get("2017", "V")})
imm_rng = {per: (imm[per], imm[per]) for per in imm}
for y in ("2015", "2016", "2017"):          # route V carries its phi range
    rr = d[(d.period == y) & (d.route == "V")].iloc[0]
    imm_rng[y] = (float(rr.low), float(rr.high))
rows4 = []
for per in PER[:-1]:
    lo, ce, hi = imm_rng[per][0] * own[per][0], imm[per] * own[per][1], imm_rng[per][1] * own[per][2]
    rows4.append(dict(period=per, route="xcheck_cts_own_share", value=own[per][1], low=own[per][0], high=own[per][2]))
    rows4.append(dict(period=per, route="xcheck_cts_cn_owned", value=ce, low=lo, high=hi))
s26 = own["2026Q1"]
rows4.append(dict(period="2026Q1", route="xcheck_cts_own_share", value=s26[1], low=s26[0], high=s26[2]))
rows4.append(dict(period="2026", route="xcheck_cts_cn_owned", value=y26[1] * s26[1], low=y26[0] * s26[0], high=y26[2] * s26[2]))
rows4.append(dict(period="2026Q1-Q3_mean_q", route="xcheck_cts_cn_owned", value=sum(q) / 3 * s26[1], low=min(q) * s26[0], high=max(q) * s26[2]))
# before 2015: no province data. 2010-14 (the same imports as the D-RS-PX2-02 assembly: 2012 customs, other years route R) keep the
# judgement central 0.40, widened to the 2015-18 province range (min of lows, max of highs)
o_l = min(OWN["pre2019"][0], *(own[p][0] for p in ("2015", "2016", "2017", "2018")))
o_h = max(OWN["pre2019"][2], *(own[p][2] for p in ("2015", "2016", "2017", "2018")))
p10 = pre[:5]
e10 = (sum(t[0] for t in p10) * o_l, sum(t[1] for t in p10) * OWN["pre2019"][1], sum(t[2] for t in p10) * o_h)
c1518 = [sum(r["low" if i == 0 else "value" if i == 1 else "high"] for r in rows4 if r["route"] == "xcheck_cts_cn_owned" and r["period"] in ("2015", "2016", "2017", "2018")) for i in range(3)]
pre19 = tuple(e10[i] + c1518[i] for i in range(3))
rows4.append(dict(period="2010-2014", route="xcheck_cts_cn_owned", value=e10[1], low=e10[0], high=e10[2]))
rows4.append(dict(period="pre2019", route="xcheck_cts_cn_owned", value=pre19[1], low=pre19[0], high=pre19[2]))
tot = [pre19[i] + sum(r["low" if i == 0 else "value" if i == 1 else "high"] for r in rows4 if r["route"] == "xcheck_cts_cn_owned" and r["period"] in [str(y) for y in range(2019, 2026)] + ["2026"]) for i in range(3)]
rows4.append(dict(period="N_W0", route="xcheck_cts_cn_owned", value=tot[1], low=tot[0], high=tot[2]))
d = pd.concat([d, pd.DataFrame(rows4)], ignore_index=True)
d.to_csv(ROOT / "research/PX2/fleet_derivation.csv", index=False, float_format="%.4f")
print(pd.DataFrame(rows4).round(3).to_string())

# ---- D-RS-PX2-05 (Fable's check of PX2): 2026 at ASML's own 2026 quarterly prices; single years carry +/-25% method error; the
# owner-share bracket widened (pre-2019 0.25-0.65, 2022 0.77-1.00). Rows appended with route suffix _v05; earlier rows unchanged.
# ASML 2026 quarterly prices: net system sales = total net sales - Installed Base Management (press releases, Form 6-K, A) x the
# technology shares on the 'Net system sales breakdown (quarterly)' slide / the slide's units (transcribed, research/PX2/data/
# asml_2026q_slides.csv; units tie to the statements' totals 79 / 91 / 121); USD at the ECB quarterly average.
sl = pd.read_csv(ROOT / "research/PX2/data/asml_2026q_slides.csv").set_index("quarter")
NSS = {"2026Q1": 8767 - 2488, "2026Q2": 9326 - 2762, "2026Q3": 11662 - 3289}
FXQ = {"2026Q1": 1.1702619047619043, "2026Q2": 1.162883870967742, "2026Q3": 1.1505272727272717}
ERR = 0.25                                       # single-year method error of the customs route (k by year 1.435 / 0.850 / 1.064)
r5, q5 = [], {}
for qq, nss in NSS.items():
    s = sl.loc[qq]
    pi = s.share_arfi_pct / 100 * nss / s.units_arfi * FXQ[qq]
    pdd = (s.share_arfdry_pct + s.share_krf_pct + s.share_iline_pct) / 100 * nss / (s.units_arfdry + s.units_krf + s.units_iline) * FXQ[qq]
    N, V = float(cu.loc[qq, "units"]), float(cu.loc[qq, "usd_m"])
    n = k * (V - N * pdd) / (pi - pdd)
    q5[qq] = n
    r5.append(dict(period=qq, route="C_v05", value=n, low=n * (1 - ERR), high=n * (1 + ERR), Pi_usd_m=pi, Pd_usd_m=pdd, N=N, V_usd_m=V, k=k))
qs = list(q5.values())
s3, mq = sum(qs), sum(qs) / 3
fy = (s3 + min(qs), s3 + mq, s3 + max(qs))
r5.append(dict(period="2026", route="FY_v05", value=fy[1], low=(s3 + min(qs)) * (1 - ERR), high=(s3 + max(qs)) * (1 + ERR)))
r5.append(dict(period="2026Q2-Q4", route="FY_v05", value=fy[1] - qs[0], low=(fy[0] - qs[0]) * (1 - ERR), high=(fy[2] - qs[0]) * (1 + ERR)))
c25 = get("2025", "C")
r5.append(dict(period="2025", route="C_v05", value=c25, low=c25 * (1 - ERR), high=c25 * (1 + ERR)))
OWN5 = {"pre2019": (0.25, 0.40, 0.65), "2019-21": (0.55, 0.70, 0.90), "2022": (0.77, 0.95, 1.00), "2023-26": (0.90, 0.95, 1.00)}
s22 = S[2022]
br = []
for i in range(3):
    br.append(pre_t[i] * OWN5["pre2019"][i] + mid[i] * OWN5["2019-21"][i] + s22 * OWN5["2022"][i] + (s2224 - s22 + y25 + fy[i]) * OWN5["2023-26"][i])
r5.append(dict(period="N_W0", route="chinese_owned_v05", value=br[1], low=br[0], high=br[2]))
for per, (a_, b_, c_) in OWN5.items():
    r5.append(dict(period=per, route="own_share_v05", value=b_, low=a_, high=c_))
d = pd.concat([d, pd.DataFrame(r5)], ignore_index=True)
d.to_csv(ROOT / "research/PX2/fleet_derivation.csv", index=False, float_format="%.4f")
print(pd.DataFrame(r5)[["period", "route", "value", "low", "high", "Pi_usd_m", "Pd_usd_m"]].round(2).to_string())
