"""Block MIRROR (2026-10-28): 8486.90 mirror-trade test for parts leakage.

China's imports of HS 8486.90 (parts and accessories of 84.86 machines) by country of ORIGIN, against partners' own exports to
China and Hong Kong (destination basis), before and after the control episodes; shifts toward hub origins; US exports to every
destination (UN Comtrade preview captures). Writes tables to docs/hillclimb/rederive/MIRROR/out/.

Run: nice -n 10 .venv-uv/bin/python -I docs/hillclimb/rederive/MIRROR/mirror.py  (cwd = repo root)
"""
from __future__ import annotations

import glob
import json
from pathlib import Path

import pandas as pd

ROOT = Path.cwd()
CL = ROOT / "trade_data" / "clean_v2"
OUT = ROOT / "docs" / "hillclimb" / "rederive" / "MIRROR" / "out"
OUT.mkdir(exist_ok=True)
pd.set_option("display.width", 250)
pd.set_option("display.max_columns", 40)

# Windows (inclusive yyyymm). B19: calendar 2019, before the 2020-22 stockpiling; B: the 12 months before the Oct 2022 rule
# (inside the stockpiling); P1 Oct 2022 rule; P2 Oct 2023 rule (and JP Jul 2023 / NL Sep 2023 just before); P3 Dec 2024 rule;
# P4 the latest months (Census, e-Stat, Comext and GACC all to 2026-08).
WIN = {"B19": ("201901", "201912"), "B": ("202110", "202209"), "P1": ("202210", "202309"), "P2": ("202310", "202411"),
       "P3": ("202412", "202511"), "P4": ("202512", "202608")}
HUBS = ["KOR", "TWN", "SGP", "MYS"]


def win_of(per: str) -> str | None:
    for k, (a, b) in WIN.items():
        if a <= per <= b:
            return k
    return None


def months(k):
    a, b = WIN[k]
    return (int(b[:4]) - int(a[:4])) * 12 + int(b[4:]) - int(a[4:]) + 1


def china():
    c = pd.read_parquet(CL / "china_monthly_spliced.parquet")
    c = c[c.flow.eq("M") & c.freq.eq("M")]
    return c


def annualise(t: pd.DataFrame) -> pd.DataFrame:
    """Sum by window -> USD m a year."""
    for k in t.columns:
        if k in WIN:
            t[k] = t[k] / months(k) * 12 / 1e6
    return t


def main():
    c = china()
    p = c[c.hs_code.str.startswith("848690") & c.partner.ne("CHN")].copy()
    p["w"] = p.period.map(win_of)
    grp = p.partner.where(p.partner.isin(["USA", "JPN", "NLD", "DEU", "AUT", "KOR", "TWN", "SGP", "MYS"]), "other")
    p["grp"] = grp
    t = annualise(p.dropna(subset=["w"]).pivot_table(index="grp", columns="w", values="value_usd", aggfunc="sum")[list(WIN)])
    t.loc["ALL"] = t.sum()
    t.loc["HUBS"] = t.loc[HUBS].sum()
    print("\n[1] China imports of 8486.90 by origin, USD m a year (window sums annualised)")
    print(t.round(0))
    t.round(1).to_csv(OUT / "china_m_8486_90_by_origin.csv")

    # Unit values by origin (USD/kg), composition / reclassification check.
    uv = p.dropna(subset=["w"]).groupby(["grp", "w"]).agg(v=("value_usd", "sum"), kg=("net_kg", "sum")).reset_index()
    uv["usd_per_kg"] = uv.v / uv.kg
    print("\n[1b] unit value USD/kg"); print(uv.pivot(index="grp", columns="w", values="usd_per_kg")[list(WIN)].round(0))

    # 8-digit split for US origin.
    ln = annualise(p[p.partner.eq("USA")].dropna(subset=["w"]).pivot_table(index="hs_code", columns="w", values="value_usd",
                                                                           aggfunc="sum")[list(WIN)])
    print("\n[1c] US origin by 8-digit line"); print(ln.round(1))

    # Tools (8486.20) by origin, for the installed-base check.
    tl = c[c.hs_code.str.startswith("848620") & c.partner.ne("CHN")].copy()
    tl["y"] = tl.period.str[:4]
    ty = tl.pivot_table(index="partner", columns="y", values="value_usd", aggfunc="sum").fillna(0) / 1e6
    py = p.assign(y=p.period.str[:4]).pivot_table(index="partner", columns="y", values="value_usd", aggfunc="sum").fillna(0) / 1e6
    print("\n[2] tools 8486.20 by origin, USD m"); print(ty.loc[["USA", "JPN", "NLD", "KOR", "SGP", "MYS", "TWN"]].round(0))
    # parts per USD of trailing-3-year tools (2026 = Jan-Sep: parts x 12/9)
    rows = []
    for o in ["USA", "JPN", "NLD", "KOR", "SGP", "MYS", "TWN"]:
        for y in range(2021, 2027):
            tools3 = sum(ty.loc[o].get(str(z), 0) for z in (y - 3, y - 2, y - 1))
            parts = py.loc[o].get(str(y), 0) * (12 / 9 if y == 2026 else 1)
            rows.append({"origin": o, "year": y, "parts": parts, "tools_prev3": tools3, "parts_per_tool3": parts / tools3 if tools3 else None})
    pt = pd.DataFrame(rows)
    print("\n[2b] parts in year / tools imported in the 3 years before (same origin)")
    print(pt.pivot(index="origin", columns="year", values="parts_per_tool3").round(3))
    pt.to_csv(OUT / "parts_per_installed_tool.csv", index=False)

    # Mirrors: partner exports to CHN and HKG, by window.
    def mir(file, rep, code6="848690"):
        d = pd.read_parquet(CL / file)
        d = d[d.reporter.eq(rep) & d.flow.eq("X") & d.freq.eq("M") & d.partner.isin(["CHN", "HKG"])]
        d = d[d.hs_code.astype(str).str.startswith(code6)].copy()
        d["w"] = d.period.map(win_of)
        last = d.period.max()
        return d, last
    mrows = []
    for rep, f in [("USA", "census_us_v2.parquet"), ("JPN", "estat_japan_v2.parquet"), ("NLD", "comext_v2.parquet"),
                   ("DEU", "comext_v2.parquet"), ("KOR", "comtrade_tl_v2.parquet"), ("SGP", "comtrade_tl_v2.parquet"),
                   ("MYS", "comtrade_tl_v2.parquet")]:
        d, last = mir(f, rep)
        for k, (a, b) in WIN.items():
            b2 = min(b, last)
            if b2 < a:
                continue
            nm = (int(b2[:4]) - int(a[:4])) * 12 + int(b2[4:]) - int(a[4:]) + 1
            sel = d[(d.period >= a) & (d.period <= b2)]
            xc = sel[sel.partner.eq("CHN")].value_usd.sum() / nm * 12 / 1e6
            xh = sel[sel.partner.eq("HKG")].value_usd.sum() / nm * 12 / 1e6
            cm = p[(p.partner.eq(rep)) & (p.period >= a) & (p.period <= b2)].value_usd.sum() / nm * 12 / 1e6
            mrows.append({"origin": rep, "w": k, "months": nm, "china_m_from_origin": cm, "x_to_chn": xc, "x_to_hkg": xh,
                          "ratio_m_over_x": cm / xc if xc else None,
                          "indirect_share": (cm - 1.05 * xc) / cm if cm else None})
    mr = pd.DataFrame(mrows)
    print("\n[3] mirror: China M by origin vs origin's X to CN (+HK), USD m a year; indirect share = (M - 1.05 X)/M")
    print(mr.round(3).to_string(index=False))
    mr.to_csv(OUT / "mirror_by_window.csv", index=False)

    # Monthly US series for episode tests.
    us, _ = mir("census_us_v2.parquet", "USA")
    usm = us.pivot_table(index="period", columns="partner", values="value_usd", aggfunc="sum").fillna(0) / 1e6
    cm = p.pivot_table(index="period", columns="partner", values="value_usd", aggfunc="sum").fillna(0) / 1e6
    mon = pd.DataFrame({"cn_m_us": cm["USA"], "cn_m_jp": cm["JPN"], "cn_m_hubs": cm[HUBS].sum(axis=1), "cn_m_all": cm.sum(axis=1),
                        "us_x_cn": usm["CHN"], "us_x_hk": usm["HKG"]}).fillna(0)
    mon.round(2).to_csv(OUT / "monthly_us.csv")
    ev = []
    for name, d0 in [("US 7 Oct 2022", "202210"), ("US 17 Oct 2023", "202311"), ("US 2 Dec 2024", "202412"),
                     ("JP 23 Jul 2023", "202307"), ("NL 1 Sep 2023", "202309")]:
        idx = list(mon.index)
        i = idx.index(d0)
        pre, post = mon.iloc[i - 6:i], mon.iloc[i:i + 6]
        r = (post.mean() / pre.mean()).to_dict()
        r = {k: round(v, 2) for k, v in r.items()}
        r["episode"] = name
        ev.append(r)
    ev = pd.DataFrame(ev).set_index("episode")
    print("\n[4] 6 months after / 6 months before, monthly means"); print(ev)
    ev.to_csv(OUT / "episodes.csv")

    # Quarterly US direct vs indirect.
    q = mon.copy()
    q["q"] = pd.PeriodIndex([f"{s[:4]}-{s[4:]}" for s in q.index], freq="M").asfreq("Q").astype(str)
    q = q[q.index <= "202608"].groupby("q").sum()
    q["indirect"] = q.cn_m_us - 1.05 * q.us_x_cn
    q["indirect_share"] = q.indirect / q.cn_m_us
    q["us_share_of_all"] = q.cn_m_us / q.cn_m_all
    q["hub_share_of_all"] = q.cn_m_hubs / q.cn_m_all
    print("\n[5] quarterly, USD m"); print(q.round(2).to_string())
    q.round(3).to_csv(OUT / "quarterly_us.csv")

    # US exports of 848690 to every partner (Comtrade preview captures).
    cap = {2019: "C-87e4f0cf998de9fa", 2020: "C-a54e2257ac9aae79", 2021: "C-39fa05b551ebf395", 2022: "C-5cf7664c5c8ba0d4",
           2023: "C-20008afdd4baef6d", 2024: "C-1b0ad51d057098e1", 2025: "C-7414fc1b2e054e90"}
    names = {0: "World", 156: "CHN", 344: "HKG", 702: "SGP", 458: "MYS", 410: "KOR", 490: "TWN", 392: "JPN", 528: "NLD",
             276: "DEU", 376: "ISR", 704: "VNM", 484: "MEX", 124: "CAN", 372: "IRL", 826: "GBR", 250: "FRA", 764: "THA",
             608: "PHL", 356: "IND", 40: "AUT", 203: "CZE"}
    rows = []
    for y, cid in cap.items():
        f = glob.glob(str(ROOT / "evidence" / "evkit" / "store" / cid[2:4] / cid / "payload*"))[0]
        for r in json.load(open(f))["data"]:
            if r["motCode"] == 0 and r["customsCode"] == "C00" and r["partner2Code"] == 0:
                rows.append({"year": y, "partner": names.get(r["partnerCode"], str(r["partnerCode"])), "v": r["primaryValue"] / 1e6})
    ux = pd.DataFrame(rows).groupby(["partner", "year"]).v.sum().unstack()
    ux = ux.loc[ux[2022].sort_values(ascending=False).index]
    print("\n[6] US-reported exports of 848690 by partner, USD m (Comtrade)"); print(ux.head(20).round(0))
    sh = ux.div(ux.loc["World"], axis=1)
    print("\n[6b] share of US world exports"); print(sh.head(14).round(3))
    ux.round(1).to_csv(OUT / "us_exports_848690_by_partner.csv")

    # Placebo / reclassification: US-origin imports of neighbouring SME-adjacent lines.
    pl = c[c.partner.eq("USA") & c.family.isin(["848180", "902610", "903289", "850440", "854370", "841410", "903149"])].copy()
    pl["w"] = pl.period.map(win_of)
    plt = annualise(pl.dropna(subset=["w"]).pivot_table(index="family", columns="w", values="value_usd", aggfunc="sum")[list(WIN)])
    print("\n[7] US-origin neighbouring lines, USD m a year (2025-26: GACC carries only some families)"); print(plt.round(0))
    plt.round(1).to_csv(OUT / "placebo_us_lines.csv")


if __name__ == "__main__":
    main()


def substitution():
    """Counterfactual US-origin flow and the share of the lost flow that reappears under other origins (re-origination) or as
    indirect US-origin (transit). Benchmarks: Japan-origin growth (uncontrolled for spares of installed tools) and the US share of
    all origins. Bases: B19 (2019, before the 2020-22 stockpiling) and B (the 12 months before the Oct 2022 rule)."""
    t = pd.read_csv(OUT / "china_m_8486_90_by_origin.csv", index_col=0)
    mr = pd.read_csv(OUT / "mirror_by_window.csv")
    us_ind = mr[mr.origin.eq("USA")].set_index("w")
    ind = (us_ind.china_m_from_origin - 1.05 * us_ind.x_to_chn)
    rows = []
    hub = ["KOR", "TWN", "SGP", "MYS"]
    broad = [i for i in t.index if i not in ("USA", "JPN", "NLD", "ALL", "HUBS")]
    for base in ("B19", "B"):
        for post in ("P1", "P2", "P3", "P4"):
            g = t.loc["JPN", post] / t.loc["JPN", base]
            us_cf_jp = t.loc["USA", base] * g
            us_cf_sh = t.loc["USA", base] / t.loc["ALL", base] * t.loc["ALL", post]
            miss = us_cf_jp - t.loc["USA", post]
            hub_x = t.loc[hub, post].sum() - t.loc[hub, base].sum() * g
            broad_x = t.loc[broad, post].sum() - t.loc[broad, base].sum() * g
            ind_cf = ind[base] * g
            rows.append({"base": base, "post": post, "jp_growth": g, "us_actual": t.loc["USA", post],
                         "us_cf_jp": us_cf_jp, "us_ratio_jp": t.loc["USA", post] / us_cf_jp,
                         "us_ratio_share": t.loc["USA", post] / us_cf_sh, "us_missing": miss,
                         "hub_excess": hub_x, "S_hub": hub_x / miss, "broad_excess": broad_x, "S_broad": broad_x / miss,
                         "us_indirect": ind[post], "us_indirect_cf": ind_cf, "transit_excess": ind[post] - ind_cf})
    s = pd.DataFrame(rows)
    print("\n[8] counterfactual and substitution (USD m a year)"); print(s.round(3).to_string(index=False))
    s.round(4).to_csv(OUT / "substitution.csv", index=False)


if __name__ == "__main__":
    substitution()
