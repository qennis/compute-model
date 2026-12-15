"""Block TT (2026-10-29): tools mirror. China's imports of SME tools (HS 8486.10, .20, .40) by country of ORIGIN against each
origin's own exports to China and Hong Kong (destination basis), by control window and by quarter. Same windows, CIF/FOB allowance
and conventions as block MIRROR (docs/hillclimb/rederive/MIRROR/mirror.py). Writes to docs/hillclimb/rederive/TT/out/.
Run: nice -n 10 .venv-uv/bin/python -I docs/hillclimb/rederive/TT/tools_mirror.py  (cwd = repo root)"""
from pathlib import Path
import pandas as pd

ROOT = Path.cwd(); CL = ROOT / "trade_data" / "clean_v2"; OUT = ROOT / "docs/hillclimb/rederive/TT/out"; OUT.mkdir(exist_ok=True)
WIN = {"B19": ("201901", "201912"), "B": ("202110", "202209"), "P1": ("202210", "202309"), "P2": ("202310", "202411"),
       "P3": ("202412", "202511"), "P4": ("202512", "202608")}
FAMS = {"tools": ("848610", "848620", "848640"), "848620": ("848620",), "848610": ("848610",), "848640": ("848640",)}
SRC = [("USA", "census_us_v2.parquet"), ("JPN", "estat_japan_v2.parquet"), ("NLD", "comext_v2.parquet"),
       ("DEU", "comext_v2.parquet"), ("KOR", "comtrade_tl_v2.parquet"), ("SGP", "comtrade_tl_v2.parquet"),
       ("MYS", "comtrade_tl_v2.parquet")]


def nmon(a, b):
    return (int(b[:4]) - int(a[:4])) * 12 + int(b[4:]) - int(a[4:]) + 1


def main():
    c = pd.read_parquet(CL / "china_monthly_spliced.parquet")
    c = c[c.flow.eq("M") & c.freq.eq("M") & c.partner.ne("CHN")].copy()
    c["f6"] = c.hs_code.str[:6]
    parts = {}
    for f, _ in SRC:
        if f not in parts:
            pass
    cache = {}
    rows, qrows = [], []
    for fam, codes in FAMS.items():
        cm = c[c.f6.isin(codes)]
        for rep, f in SRC:
            if f not in cache:
                d = pd.read_parquet(CL / f)
                cache[f] = d[d.flow.eq("X") & d.freq.eq("M") & d.partner.isin(["CHN", "HKG"])].copy()
            d = cache[f]
            d = d[d.reporter.eq(rep) & d.hs_code.astype(str).str[:6].isin(codes)]
            last = min(d.period.max(), "202608")
            for k, (a, b) in WIN.items():
                b2 = min(b, last); n = nmon(a, b2)
                sel = d[d.period.between(a, b2)]
                xc = sel[sel.partner.eq("CHN")].value_usd.sum() / n * 12 / 1e6
                xh = sel[sel.partner.eq("HKG")].value_usd.sum() / n * 12 / 1e6
                m = cm[cm.partner.eq(rep) & cm.period.between(a, b2)].value_usd.sum() / n * 12 / 1e6
                rows.append({"fam": fam, "origin": rep, "w": k, "months": n, "china_m": m, "x_chn": xc, "x_hkg": xh,
                             "indirect": m - 1.05 * xc, "indirect_share": (m - 1.05 * xc) / m if m else None,
                             "indirect_share_hk": (m - 1.05 * (xc + xh)) / m if m else None})
            if fam == "tools":
                mq = cm[cm.partner.eq(rep)].assign(q=lambda x: x.period.str[:4] + "Q" + ((x.period.str[4:].astype(int) - 1) // 3 + 1).astype(str))
                xq = d[d.partner.eq("CHN")].assign(q=lambda x: x.period.str[:4] + "Q" + ((x.period.str[4:].astype(int) - 1) // 3 + 1).astype(str))
                xq = xq[xq.period <= "202606"]; mq = mq[mq.period <= "202606"]
                qq = pd.DataFrame({"china_m": mq.groupby("q").value_usd.sum() / 1e6, "x_chn": xq.groupby("q").value_usd.sum() / 1e6}).fillna(0)
                qq["origin"] = rep
                qrows.append(qq.reset_index())
    t = pd.DataFrame(rows)
    t.round(4).to_csv(OUT / "tools_mirror_by_window.csv", index=False)
    pd.set_option("display.width", 250)
    for fam in FAMS:
        x = t[t.fam.eq(fam)]
        print(f"\n== {fam}: China M by origin (USD m/yr)"); print(x.pivot(index="origin", columns="w", values="china_m")[list(WIN)].round(0))
        print(f"-- origin's X to CHN"); print(x.pivot(index="origin", columns="w", values="x_chn")[list(WIN)].round(0))
        print(f"-- indirect share (M-1.05X)/M"); print(x.pivot(index="origin", columns="w", values="indirect_share")[list(WIN)].round(2))
        print(f"-- indirect share incl HK"); print(x.pivot(index="origin", columns="w", values="indirect_share_hk")[list(WIN)].round(2))
    q = pd.concat(qrows); q["indirect"] = q.china_m - 1.05 * q.x_chn
    q.round(2).to_csv(OUT / "tools_mirror_quarterly.csv", index=False)
    print("\n== quarterly tools, US and JP and NL"); 
    for o in ("USA", "JPN", "NLD"):
        print(o); print(q[q.origin.eq(o)].set_index("q")[["china_m", "x_chn", "indirect"]].T.round(0).to_string())


if __name__ == "__main__":
    main()


def substitution():
    """Tools (848610+20+40). Counterfactual US-origin flow grown at Japan-origin's rate from a base window; transit measured as the
    US-origin flow China records beyond what US direct exports carried, with the direct-to-recorded ratio a = M/X of the base window
    held fixed (a < 1 before the rules: the US booked more tools to China than China recorded as US-origin); re-origination as
    other origins' growth beyond Japan's. Shares are of the lost US-origin flow (cf - actual) or of the lost direct flow."""
    t = pd.read_csv(OUT / "tools_mirror_by_window.csv")
    t = t[t.fam.eq("tools")]
    M = t.pivot(index="origin", columns="w", values="china_m"); X = t.pivot(index="origin", columns="w", values="x_chn")
    c = pd.read_parquet(CL / "china_monthly_spliced.parquet")
    c = c[c.flow.eq("M") & c.freq.eq("M") & c.partner.ne("CHN") & c.hs_code.str[:6].isin(FAMS["tools"])]
    allm = {}
    for k, (a, b) in WIN.items():
        b2 = min(b, "202608"); n = nmon(a, b2)
        s = c[c.period.between(a, b2)].groupby("partner").value_usd.sum() / n * 12 / 1e6
        allm[k] = s
    A = pd.DataFrame(allm).fillna(0)
    hubs = ["KOR", "TWN", "SGP", "MYS"]; broad = [i for i in A.index if i not in ("USA", "JPN", "NLD")]
    rows = []
    for base in ("B19", "B"):
        a = M.loc["USA", base] / X.loc["USA", base]
        for post in ("P1", "P2", "P3", "P4"):
            g = A.loc["JPN", post] / A.loc["JPN", base]
            cf = A.loc["USA", base] * g; act = A.loc["USA", post]
            cfx = X.loc["USA", base] * g; actx = X.loc["USA", post]
            transit = act - a * actx                     # US-origin arrivals beyond what direct exports carried (base ratio)
            transit_cf = 0.0                              # by construction, zero in the base window
            lost = cf - a * actx                          # recorded US-origin flow that direct exports no longer carry
            rows.append({"base": base, "post": post, "jp_growth": round(g, 3), "a_base": round(a, 3), "us_m": act, "us_m_cf": cf,
                         "us_ratio": act / cf, "us_x": actx, "us_x_cf": cfx, "us_x_ratio": actx / cfx,
                         "transit": transit, "transit_share_of_lost": transit / lost,
                         "hub_excess": A.loc[hubs, post].sum() - A.loc[hubs, base].sum() * g,
                         "MYS_excess": A.loc["MYS", post] - A.loc["MYS", base] * g,
                         "broad_excess": A.loc[broad, post].sum() - A.loc[broad, base].sum() * g,
                         "us_lost": cf - act})
    s = pd.DataFrame(rows)
    s["S_hub"] = s.hub_excess / s.us_lost; s["S_broad"] = s.broad_excess / s.us_lost
    s["S_hub_exMYS"] = (s.hub_excess - s.MYS_excess) / s.us_lost
    s.round(3).to_csv(OUT / "tools_substitution.csv", index=False)
    print("\n== tools substitution (USD m a year)"); print(s.round(2).to_string(index=False))
    A.round(1).to_csv(OUT / "tools_china_m_by_origin_all.csv")


if __name__ == "__main__":
    substitution()


def episodes():
    """Six months after each control date against the six months before, monthly means, tools (848610+20+40). 2025-26 step: the
    BIS Affiliates rule (29 Sep 2025; suspended 10 Nov 2025) and the end of the Samsung/SK hynix/Intel VEU authorisations (31 Dec 2025)."""
    c = pd.read_parquet(CL / "china_monthly_spliced.parquet")
    c = c[c.flow.eq("M") & c.freq.eq("M") & c.hs_code.str[:6].isin(FAMS["tools"])]
    cm = c.pivot_table(index="period", columns="partner", values="value_usd", aggfunc="sum").fillna(0) / 1e6
    def x(f, rep):
        d = pd.read_parquet(CL / f)
        d = d[d.reporter.eq(rep) & d.flow.eq("X") & d.freq.eq("M") & d.partner.eq("CHN") & d.hs_code.astype(str).str[:6].isin(FAMS["tools"])]
        return d.groupby("period").value_usd.sum() / 1e6
    mon = pd.DataFrame({"cn_m_us": cm["USA"], "us_x_cn": x("census_us_v2.parquet", "USA"), "cn_m_jp": cm["JPN"],
                        "jp_x_cn": x("estat_japan_v2.parquet", "JPN"), "cn_m_nl": cm["NLD"], "nl_x_cn": x("comext_v2.parquet", "NLD"),
                        "cn_m_all": cm.drop(columns=["CHN"], errors="ignore").sum(axis=1)}).fillna(0)
    mon = mon[mon.index <= "202608"]
    mon["us_indirect"] = mon.cn_m_us - 1.05 * mon.us_x_cn
    mon.round(2).to_csv(OUT / "tools_monthly.csv")
    ev = []
    for name, d0 in [("US 7 Oct 2022", "202210"), ("US 17 Oct 2023 (eff. 17 Nov)", "202311"), ("US 2 Dec 2024", "202412"),
                     ("US 29 Sep 2025 affiliates rule", "202510"), ("VEU end 31 Dec 2025", "202601"),
                     ("JP 23 Jul 2023", "202307"), ("NL 1 Sep 2023", "202309")]:
        i = list(mon.index).index(d0)
        pre, post = mon.iloc[i - 6:i], mon.iloc[i:i + 6]
        r = {k: round(post[k].mean() / pre[k].mean(), 2) for k in mon.columns if k != "us_indirect"}
        r["us_indirect_pre"] = round(pre.us_indirect.mean(), 1); r["us_indirect_post"] = round(post.us_indirect.mean(), 1)
        r["post_months"] = len(post); r["episode"] = name
        ev.append(r)
    ev = pd.DataFrame(ev).set_index("episode")
    print("\n== tools episodes: 6 months after / 6 before (indirect in USD m a month)"); print(ev.to_string())
    ev.to_csv(OUT / "tools_episodes.csv")


if __name__ == "__main__":
    episodes()


def step_leak():
    """Per control step: the rise in the US-origin indirect flow as a share of the fall in US direct exports (both monthly means,
    6 months after against 6 before; direct at 1.05 CIF/FOB). Without and with a Japan-origin benchmark for the direct flow's
    counterfactual (direct pre x Japan's post/pre)."""
    mon = pd.read_csv(OUT / "tools_monthly.csv", dtype={"period": str}).set_index("period")
    rows = []
    for name, d0 in [("US Oct 2022", "202210"), ("US Oct 2023 (eff. Nov)", "202311"), ("US Dec 2024", "202412"),
                     ("US Sep 2025 affiliates", "202510"), ("VEU end Dec 2025", "202601")]:
        i = list(mon.index).index(d0)
        pre, post = mon.iloc[i - 6:i].mean(), mon.iloc[i:i + 6].mean()
        g = post.cn_m_jp / pre.cn_m_jp
        dfall = 1.05 * (pre.us_x_cn - post.us_x_cn); dfall_b = 1.05 * (pre.us_x_cn * g - post.us_x_cn)
        drise = post.us_indirect - pre.us_indirect
        prop = {}
        for a in (0.731, 0.798):                         # base-window ratios M/X (B and B19, tools_substitution.csv)
            tr_pre, tr_post = pre.cn_m_us - a * pre.us_x_cn, post.cn_m_us - a * post.us_x_cn
            prop[f"transit_rise_per_fall_a{a}"] = (tr_post - tr_pre) / (a * (pre.us_x_cn - post.us_x_cn)) if pre.us_x_cn > post.us_x_cn else None
        rows.append({**prop, "step": name, "us_m_pre": pre.cn_m_us, "us_m_post": post.cn_m_us, "us_x_pre": pre.us_x_cn, "us_x_post": post.us_x_cn, "indirect_pre": pre.us_indirect,
                     "indirect_post": post.us_indirect, "leak_per_direct_fall": drise / dfall if dfall > 0 else None,
                     "jp_growth": g, "leak_per_direct_fall_jpbench": drise / dfall_b if dfall_b > 0 else None})
    s = pd.DataFrame(rows)
    print("\n== step leak (USD m a month)"); print(s.round(2).to_string(index=False))
    s.round(3).to_csv(OUT / "tools_step_leak.csv", index=False)
    # whole-period: Sep 2024-Aug 2025 against Sep 2025-Aug 2026
    a = mon.loc["202409":"202508"].mean(); b = mon.loc["202509":"202608"].mean()
    print("\nyear to Aug 2025 vs year to Aug 2026, USD m a month:", {k: (round(a[k], 1), round(b[k], 1)) for k in ("cn_m_us", "us_x_cn", "us_indirect", "cn_m_jp", "cn_m_all")})


if __name__ == "__main__":
    step_leak()
