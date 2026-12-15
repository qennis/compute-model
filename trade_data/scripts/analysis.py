"""Build the tables and charts behind REPORT.md from clean/comtrade_tl.parquet (+ Comext).

Writes out/*.csv, out/*.png and out/tables.md (all tables as markdown, in question order).
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from common import CLEAN, OUT

T = pd.read_parquet(CLEAN / "comtrade_tl.parquet")
MD: list[str] = []

CONTROL_DATES = {"2022-10": "Oct 2022 (US)", "2023-10": "Oct 2023 (US)", "2024-09": "Sep 2024 (NL)",
                 "2024-12": "Dec 2024 (US)", "2026-04": "Apr 2026 (MATCH)"}
# HS6-prefix groups (work for China's 8-digit lines and for partners' national lines alike)
GROUPS = {
    "SME parts (8486.90)": ["848690"],
    "Vacuum pumps (8414.10)": ["841410"],
    "Valves (8481.80)": ["848180"],
    "Flow meters/MFC (9026.10+9032.89)": ["902610", "903289"],
    "Static converters (8504.40)": ["850440"],
    "RF/other elec. machines (8543.20+8543.70)": ["854320", "854370"],
    "Technical ceramics (6903+6909+6914)": ["6903", "6909", "6914"],
    "Quartz/glass articles (7020.00)": ["702000"],
    "O-rings/seals (4016.93)": ["401693"],
    "Photoresist etc. (3707.90)": ["370790"],
}
MIRROR6 = ["JPN", "NLD", "USA", "DEU", "SGP", "MYS"]  # KOR stops 2025-12 on Comtrade
MIRROR5 = ["JPN", "NLD", "USA", "DEU", "MYS"]  # SGP stops 2026-03


def md(title: str, df: pd.DataFrame | None = None, note: str = "", floatfmt: str = ",.1f"):
    MD.append(f"\n### {title}\n")
    if note:
        MD.append(note + "\n")
    if df is not None:
        MD.append(to_md(df, floatfmt))
        MD.append("")


def to_md(df: pd.DataFrame, floatfmt: str) -> str:
    """Minimal markdown table writer (avoids the optional `tabulate` dependency)."""
    d = df.reset_index()
    cols = [" / ".join(str(x) for x in c if str(x) != "") if isinstance(c, tuple) else str(c) for c in d.columns]

    def cell(v):
        if isinstance(v, float):
            return "" if pd.isna(v) else format(v, floatfmt)
        return "" if v is None else str(v)

    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    lines += ["| " + " | ".join(cell(v) for v in row) + " |" for row in d.itertuples(index=False, name=None)]
    return "\n".join(lines)


def grp(code: str) -> str | None:
    for g, prefs in GROUPS.items():
        if code.startswith(tuple(prefs)):
            return g
    return None


def sel(reporter=None, flow=None, freq=None, partner=None, prefix=None) -> pd.DataFrame:
    d = T
    if reporter:
        d = d[d.reporter.isin([reporter] if isinstance(reporter, str) else reporter)]
    if flow:
        d = d[d.flow == flow]
    if freq:
        d = d[d.freq == freq]
    if partner:
        d = d[d.partner.isin([partner] if isinstance(partner, str) else partner)]
    if prefix:
        d = d[d.hs_code.str.startswith(tuple([prefix] if isinstance(prefix, str) else prefix))]
    return d.copy()


def shift(period: str, k: int) -> str:
    y, m = int(period[:4]), int(period[4:6]) + k
    y, m = y + (m - 1) // 12, (m - 1) % 12 + 1
    return f"{y}{m:02d}"


# ---------------------------------------------------------------- A1 stockpiling
def a1():
    chn = sel("CHN", "M", "M")
    chn["group"] = chn.hs_code.map(grp)
    chn = chn.dropna(subset=["group"])
    s_chn = chn.groupby(["group", "period"]).value_usd.sum().unstack(0)
    mir = sel(MIRROR6 + ["KOR"], "X", "M", "CHN")
    mir["group"] = mir.hs_code.map(grp)
    mir = mir.dropna(subset=["group"])
    s6 = mir[mir.reporter.isin(MIRROR6)].groupby(["group", "period"]).value_usd.sum().unstack(0)
    s6 = s6[s6.index <= "202603"]
    s5 = mir[mir.reporter.isin(MIRROR5)].groupby(["group", "period"]).value_usd.sum().unstack(0)
    s5 = s5[s5.index <= "202607"]
    long = pd.concat([s_chn.stack().rename("value_usd").reset_index().assign(series="China-reported imports, all origins"),
                      s6.stack().rename("value_usd").reset_index().assign(series="Mirror exports to China, JPN+NLD+USA+DEU+SGP+MYS"),
                      s5.stack().rename("value_usd").reset_index().assign(series="Mirror exports to China, JPN+NLD+USA+DEU+MYS")])
    long.to_csv(OUT / "A1_stockpile_monthly.csv", index=False)

    rows = []
    for name, s in (("China-reported", s_chn), ("Mirror (6 exporters)", s6)):
        for d, lab in CONTROL_DATES.items():
            p0 = d.replace("-", "")
            pre = [shift(p0, -k) for k in (3, 2, 1)]
            yago = [shift(p, -12) for p in pre]
            base = [shift(p0, -k) for k in range(15, 3, -1)]
            if not set(pre + yago + base) <= set(s.index):
                continue
            for g in GROUPS:
                if g not in s:
                    continue
                v = s[g]
                rows.append({"series": name, "control": lab, "group": g, "pre3_usd_m": v[pre].sum() / 1e6,
                             "yoy_pct": 100 * (v[pre].sum() / v[yago].sum() - 1),
                             "vs_prior12_avg_pct": 100 * (v[pre].mean() / v[base].mean() - 1)})
    r = pd.DataFrame(rows)
    r.to_csv(OUT / "A1_stockpile_test.csv", index=False)
    for name in r.series.unique():
        for col, lab in (("yoy_pct", "3 months before the control date vs the same 3 months a year earlier, %"),
                         ("vs_prior12_avg_pct", "3 months before the control date vs the monthly average of the 12 months before that, %")):
            p = r[r.series == name].pivot(index="group", columns="control", values=col)
            p = p[[c for c in CONTROL_DATES.values() if c in p]].reindex(list(GROUPS))
            md(f"A1. Stockpiling test, {name}: {lab}", p, floatfmt="+.0f")

    fig, axes = plt.subplots(5, 2, figsize=(13, 15), sharex=True)
    for ax, g in zip(axes.ravel(), GROUPS):
        for s, lab, c in ((s_chn, "China-reported imports (all origins)", "#1f4e79"),
                          (s5, "Mirror: exports to China from JPN+NLD+USA+DEU+MYS", "#c55a11")):
            if g in s:
                v = s[g] / 1e6
                ax.plot(pd.to_datetime(v.index, format="%Y%m"), v.rolling(3).mean(), label=lab, color=c, lw=1.6)
        for d in CONTROL_DATES:
            ax.axvline(pd.Timestamp(d + "-01"), color="grey", ls="--", lw=0.8)
        ax.set_title(g, fontsize=10, loc="left")
        ax.set_ylabel("USD m / month (3-mo avg)", fontsize=8)
        ax.set_ylim(bottom=0)
        ax.grid(alpha=0.25)
    axes[0, 0].legend(fontsize=8, loc="upper left")
    fig.suptitle("China imports of fab parts and consumables vs export-control dates (dashed)", y=0.995)
    fig.tight_layout()
    fig.savefig(OUT / "A1_stockpiling.png", dpi=130)
    plt.close(fig)

    ann = sel("CHN", "M", "A")
    ann["group"] = ann.hs_code.map(grp)
    p = ann.dropna(subset=["group"]).pivot_table(index="group", columns="period", values="value_usd", aggfunc="sum").reindex(list(GROUPS)) / 1e9
    md("A1. China-reported annual imports by group, USD bn (all origins)", p, floatfmt=".2f")


# ---------------------------------------------------------------- A2 origin shares
def a2():
    ann = sel("CHN", "M", "A")
    ann["group"] = ann.hs_code.map(grp)
    ann = ann.dropna(subset=["group"])
    g = ann.groupby(["group", "period", "partner"]).value_usd.sum().reset_index()
    g["share_pct"] = 100 * g.value_usd / g.groupby(["group", "period"]).value_usd.transform("sum")
    g.to_csv(OUT / "A2_origin_shares.csv", index=False)
    keep = ["JPN", "USA", "NLD", "KOR", "TWN", "SGP", "MYS", "DEU"]
    for grp_name in GROUPS:
        x = g[g.group == grp_name]
        p = x[x.partner.isin(keep)].pivot(index="partner", columns="period", values="share_pct").reindex(keep)
        tot = x.groupby("period").value_usd.sum() / 1e6
        p.loc["Total, USD m"] = tot
        md(f"A2. {grp_name}: origin share of China's imports, % of value", p, floatfmt=".1f")
    # dominant 8-digit lines of 8486.90 by origin, value
    x = ann[ann.hs_code.str.startswith("848690")]
    p = x[x.partner.isin(["JPN", "USA", "NLD"])].pivot_table(index=["hs_code", "partner"], columns="period", values="value_usd", aggfunc="sum") / 1e6
    md("A2. China 8486.90 sublines from Japan / US / Netherlands, USD m", p, floatfmt=",.0f")


# ---------------------------------------------------------------- A3 litho units
def a3():
    LITHO = ["84862031", "84862039"]
    ann = sel("CHN", "M", "A", prefix=LITHO)
    rows = []
    for origin in ["NLD", "JPN"]:
        x = ann[ann.partner == origin].pivot_table(index="period", columns="hs_code", values=["qty", "value_usd"], aggfunc="sum").fillna(0)
        for y in x.index:
            u31, u39 = x.loc[y, ("qty", "84862031")], x.loc[y, ("qty", "84862039")]
            v = x.loc[y, "value_usd"].sum()
            rows.append({"origin": origin, "year": y, "units_84862031": u31, "units_84862039": u39, "units_total": u31 + u39,
                         "value_usd_m": v / 1e6, "avg_unit_value_usd_m": v / 1e6 / (u31 + u39)})
    r = pd.DataFrame(rows)
    nl = r[r.origin == "NLD"].set_index("year").drop(columns="origin")
    # Implied immersion count: units = Ni + Nd, value = Ni*Pi + Nd*Pd  ->  Ni = (V - N*Pd)/(Pi - Pd)
    for pi, pd_ in ((70, 10), (75, 12), (85, 20)):
        nl[f"implied_immersion_Pi{pi}_Pd{pd_}"] = ((nl.value_usd_m - nl.units_total * pd_) / (pi - pd_)).clip(lower=0)
    nl.loc["2019-2025"] = nl.sum(numeric_only=True)
    nl.loc["2019-2025", "avg_unit_value_usd_m"] = nl.loc["2019-2025", "value_usd_m"] / nl.loc["2019-2025", "units_total"]
    r.to_csv(OUT / "A3_litho_china_reported.csv", index=False)
    nl.to_csv(OUT / "A3_litho_from_NL.csv")
    md("A3. China-reported imports of lithography tools (8486.2031 + 8486.2039) of Dutch origin", nl, floatfmt=",.0f",
       note="Units are whole machines of any type (immersion, dry ArF, KrF, i-line; new or used). "
            "`implied_immersion_*` solves units and value for the immersion count under an assumed average price "
            "(Pi, USD m) for immersion and (Pd) for everything else.")
    md("A3. Same, Japanese origin (Nikon/Canon; mostly non-immersion)", r[r.origin == "JPN"].set_index("year").drop(columns="origin"), floatfmt=",.0f")
    # monthly Dutch-origin units (China-reported, to 2024-12)
    m = sel("CHN", "M", "M", "NLD", LITHO).groupby("period").agg(units=("qty", "sum"), value_usd_m=("value_usd", lambda s: s.sum() / 1e6))
    m["avg_unit_value_usd_m"] = m.value_usd_m / m.units
    m.to_csv(OUT / "A3_litho_from_NL_monthly.csv")
    # mirror: NL-reported exports of 8486.20 to China (Comtrade and Comext)
    x = sel("NLD", "X", "M", "CHN", "848620")
    x["year"] = x.period.str[:4]
    mir = x.groupby("year").agg(months=("period", "nunique"), value_usd_m=("value_usd", lambda s: s.sum() / 1e6),
                                net_tonnes=("net_kg", lambda s: s.sum() / 1e3))
    try:
        cx = pd.read_parquet(CLEAN / "comext_nl_de_to_cn.parquet")
        cx = cx[(cx.reporter == "NLD") & (cx.hs_code == "84862000")]
        mir["comext_value_usd_m"] = cx.groupby(cx.period.str[:4]).value_usd.sum() / 1e6
        mir["comext_net_tonnes"] = cx.groupby(cx.period.str[:4]).net_kg.sum() / 1e3
    except FileNotFoundError:
        pass
    mir.to_csv(OUT / "A3_litho_NL_mirror.csv")
    md("A3. Mirror: Netherlands-reported exports of 8486.20 (all wafer-fab machines, not only litho) to China", mir, floatfmt=",.0f",
       note="CN8 84862000 is a single Dutch line with no machine count (Comtrade's `qty` for it is just kilograms again; Comext has no supplementary unit).")
    m26 = x[x.period >= "202401"].groupby("period").agg(net_tonnes=("net_kg", lambda s: s.sum() / 1e3), value_usd_m=("value_usd", lambda s: s.sum() / 1e6))
    md("A3. Netherlands-reported exports of 8486.20 to China, monthly 2024-2026", m26, floatfmt=",.0f")
    h = x.assign(h=x.period.str[:4] + "H" + ((x.period.str[4:].astype(int) - 1) // 6 + 1).astype(str)).groupby("h").value_usd.sum() / 1e6
    md("A3. Same by half-year, USD m (2026H2 = July only)", h.to_frame("value_usd_m").T, floatfmt=",.0f")


# ---------------------------------------------------------------- A4 photoresist
def a4():
    ann = sel("CHN", "M", "A", "JPN", "370790")
    ann["tonnes"] = ann.net_kg / 1e3
    ann["usd_per_kg"] = ann.value_usd / ann.net_kg
    p = ann.pivot_table(index="hs_code", columns="period", values=["tonnes", "usd_per_kg"]).stack(0, future_stack=True)
    md("A4. China-reported imports of 3707.90 from Japan by 8-digit line: tonnes and USD/kg", p, floatfmt=",.0f")
    ann.to_csv(OUT / "A4_photoresist_china_from_japan_annual.csv", index=False)
    allo = sel("CHN", "M", "A", prefix="37079090")
    allo = allo[allo.period == "2025"].assign(tonnes=lambda d: d.net_kg / 1e3, usd_per_kg=lambda d: d.value_usd / d.net_kg,
                                              value_usd_m=lambda d: d.value_usd / 1e6)
    md("A4. China-reported imports of 3707.9090 in 2025 by origin (top 8)",
       allo.sort_values("value_usd", ascending=False).head(8).set_index("partner")[["value_usd_m", "tonnes", "usd_per_kg"]], floatfmt=",.0f")
    m = sel("CHN", "M", "M", "JPN", "37079090").assign(series="China-reported import, 37079090 from Japan")
    j = sel("JPN", "X", "M", "CHN", "370790").assign(series="Japan-reported export, 3707.90 to China")
    mm = pd.concat([m, j]).groupby(["series", "period"]).agg(tonnes=("net_kg", lambda s: s.sum() / 1e3), value_usd=("value_usd", "sum")).reset_index()
    mm["usd_per_kg"] = mm.value_usd / mm.tonnes / 1e3
    mm.to_csv(OUT / "A4_photoresist_japan_china_monthly.csv", index=False)
    w = mm[mm.period >= "202401"].pivot(index="period", columns="series", values=["tonnes", "usd_per_kg"])
    md("A4. Japan to China 3707.90, monthly from 2024: tonnes and USD/kg, both reporters", w, floatfmt=",.0f")
    # 3707.10 (sensitising emulsions): Chinese declarations also put semiconductor resist here
    e = sel("CHN", "M", "A", prefix="370710")
    if len(e):
        ej = e[e.partner == "JPN"].groupby("period").agg(japan_tonnes=("net_kg", lambda s: s.sum() / 1e3), japan_usd_m=("value_usd", lambda s: s.sum() / 1e6))
        ej["japan_usd_per_kg"] = ej.japan_usd_m * 1e3 / ej.japan_tonnes
        ea = e.groupby("period").agg(all_tonnes=("net_kg", lambda s: s.sum() / 1e3), all_usd_m=("value_usd", lambda s: s.sum() / 1e6))
        ea["all_usd_per_kg"] = ea.all_usd_m * 1e3 / ea.all_tonnes
        md("A4. China-reported imports of 3707.1000 (sensitising emulsions), from Japan and from all origins", ej.join(ea), floatfmt=",.0f")
        t25 = e[e.period == "2025"].assign(usd_m=lambda d: d.value_usd / 1e6, tonnes=lambda d: d.net_kg / 1e3, usd_per_kg=lambda d: d.value_usd / d.net_kg)
        md("A4. 3707.1000 in 2025 by origin (top 6)", t25.sort_values("usd_m", ascending=False).head(6).set_index("partner")[["usd_m", "tonnes", "usd_per_kg"]], floatfmt=",.0f")
    em = pd.concat([sel("CHN", "M", "M", "JPN", "370710").assign(series="China-reported import"),
                    sel("JPN", "X", "M", "CHN", "370710").assign(series="Japan-reported export")])
    if len(em):
        em["q"] = pd.PeriodIndex(pd.to_datetime(em.period, format="%Y%m"), freq="Q").astype(str)
        eq = em.groupby(["series", "q"]).agg(tonnes=("net_kg", lambda s: s.sum() / 1e3), usd_m=("value_usd", lambda s: s.sum() / 1e6)).reset_index()
        eq["usd_per_kg"] = eq.usd_m * 1e3 / eq.tonnes
        eq.to_csv(OUT / "A4_370710_japan_china_quarterly.csv", index=False)
        md("A4. Japan to China 3707.10, quarterly from 2023 (2026Q3 = July only)", eq[eq.q >= "2023Q1"].pivot(index="q", columns="series", values=["tonnes", "usd_m", "usd_per_kg"]), floatfmt=",.0f")
    # Korea benchmark (Korea files only 6-digit lines to Comtrade, so no semiconductor-resist split)
    k = sel("KOR", "M", "M", "JPN", ["370790", "370710"])
    if len(k):
        k["year"] = k.period.str[:4]
        kk = k.groupby(["hs_code", "year"]).agg(tonnes=("net_kg", lambda s: s.sum() / 1e3), value_usd_m=("value_usd", lambda s: s.sum() / 1e6))
        kk["usd_per_kg"] = kk.value_usd_m * 1e3 / kk.tonnes
        kk.reset_index().to_csv(OUT / "A4_korea_benchmark.csv", index=False)
        md("A4. Benchmark: Korea-reported imports of 3707.10 and 3707.90 from Japan (6-digit only on Comtrade)", kk.unstack("year").stack(0, future_stack=True), floatfmt=",.0f")


# ---------------------------------------------------------------- B: US grid equipment
def us_imports(prefix, start="2022"):
    d = sel("USA", "M", "M", prefix=prefix)
    d["year"] = d.period.str[:4]
    return d[d.year >= start]


def desc_map() -> dict:
    try:
        return pd.read_csv(CLEAN / "us_hts10_desc.csv", dtype=str).set_index("hs_code").desc.to_dict()
    except FileNotFoundError:
        return {}


def ylab(d):
    last = d.groupby("year").period.max()
    return {y: (y if p.endswith("12") else f"{y} (Jan-{pd.Timestamp(p + '01').strftime('%b')})") for y, p in last.items()}


def b1():
    d = us_imports(["850421", "850422", "850423", "850431", "850432", "850433", "850434"])
    lab = ylab(d)
    c = d[d.partner == "CHN"]
    u = c.pivot_table(index="hs_code", columns="year", values="qty", aggfunc="sum").rename(columns=lab)
    tot = d.pivot_table(index="hs_code", columns="year", values="qty", aggfunc="sum").rename(columns=lab)
    v = c.pivot_table(index="hs_code", columns="year", values="value_usd", aggfunc="sum").rename(columns=lab) / 1e6
    vt = d.pivot_table(index="hs_code", columns="year", values="value_usd", aggfunc="sum").rename(columns=lab) / 1e6
    md("B1. US imports of transformers from China by HTS10 line: units", u, floatfmt=",.0f")
    md("B1. Same: China's share of units, %", 100 * u / tot, floatfmt=".1f")
    md("B1. Same: value from China, USD m", v, floatfmt=",.1f")
    md("B1. Same: China's share of value, %", 100 * v / vt, floatfmt=".1f")
    md("B1. US imports from all origins: units", tot, floatfmt=",.0f")
    pd.concat({"china_units": u, "all_units": tot, "china_usd_m": v, "all_usd_m": vt}).to_csv(OUT / "B1_us_transformers.csv")
    # The Bloomberg/WoodMac window: Jan-Oct 2025 vs 2022. The 2022 US tariff-line files have no
    # quantities, so the 2022 baseline comes from Comtrade's HS6 "final" data.
    f = pd.read_csv(CLEAN / "comtrade_final_us_transformers.csv", dtype={"hs_code": str, "period": str})
    fc = f[f.partner == "CHN"].pivot_table(index="hs_code", columns="period", values="qty", aggfunc="sum")
    w = c[(c.period >= "202501") & (c.period <= "202510")]
    fc["2025 Jan-Oct (HTS10 sum)"] = w.groupby(w.hs_code.str[:6]).qty.sum()
    fc.index = fc.index.map({"850421": "8504.21 liquid <=650 kVA", "850422": "8504.22 liquid 650 kVA-10 MVA", "850423": "8504.23 liquid >10 MVA",
                             "850431": "8504.31 other <=1 kVA", "850432": "8504.32 other 1-16 kVA", "850433": "8504.33 other 16-500 kVA",
                             "850434": "8504.34 other >500 kVA"})
    md("B1. US imports of transformers from China at HS6, units by year (Comtrade final data) - which line fits '<1,500 in 2022 -> >8,000 in Jan-Oct 2025'?",
       fc, floatfmt=",.0f")
    w10 = w[w.hs_code.str.startswith(("850422", "850423", "850434"))].groupby("hs_code").agg(units=("qty", "sum"), usd_m=("value_usd", lambda s: s.sum() / 1e6))
    md("B1. Jan-Oct 2025 from China, HTS10 lines above 650 kVA", w10, floatfmt=",.1f")
    # unit values: are the Chinese 'units' plausible transformers of that size class?
    y25 = d[(d.year == "2025") & d.hs_code.str.startswith(("850421", "850422", "850423", "850434"))].assign(china=lambda x: x.partner.eq("CHN").map({True: "China", False: "Other origins"}))
    uv = y25.groupby(["hs_code", "china"]).agg(units=("qty", "sum"), usd=("value_usd", "sum"))
    uv["usd_per_unit"] = uv.usd / uv.units
    md("B1. Average declared value per unit, 2025: China vs other origins (USD)", uv.usd_per_unit.unstack(), floatfmt=",.0f")
    cu = c[c.hs_code == "8504220080"].groupby("year").agg(units=("qty", "sum"), usd=("value_usd", "sum"))
    cu["usd_per_unit"] = cu.usd / cu.units
    md("B1. 8504.22.0080 (2.5-10 MVA) from China: units and value per unit", cu.rename(index=lab), floatfmt=",.0f")
    big = d[d.hs_code == "8504230080"]
    p = big.pivot_table(index="partner", columns="year", values="qty", aggfunc="sum").rename(columns=lab)
    p = p.sort_values(p.columns[-2], ascending=False).head(10)
    p.loc["All origins"] = big.groupby("year").qty.sum().rename(lab)
    md("B1. US imports of >100 MVA transformers (8504.23.0080) by origin: units", p, floatfmt=",.0f")
    # Korea mirror, Mexico imports of 8504.23 from China
    k = sel("KOR", "X", "A", "USA", "850423").groupby("period").agg(value_usd_m=("value_usd", lambda s: s.sum() / 1e6), net_tonnes=("net_kg", lambda s: s.sum() / 1e3))
    us = d[(d.partner == "KOR") & d.hs_code.str.startswith("850423")].groupby("year").value_usd.sum() / 1e6
    k["us_reported_imports_from_korea_usd_m"] = us
    md("B. Korea-reported exports of 8504.23 to the US (annual)", k, floatfmt=",.0f")
    mx = sel("MEX", "M", "A", prefix="850423")
    g = mx.groupby("period").value_usd.sum() / 1e6
    gc = mx[mx.partner == "CHN"].groupby("period").agg(china_usd_m=("value_usd", lambda s: s.sum() / 1e6), china_units=("qty", "sum"))
    gc["all_origins_usd_m"] = g
    gc["china_share_pct"] = 100 * gc.china_usd_m / gc.all_origins_usd_m
    md("B. Mexico-reported imports of 8504.23 (>10 MVA transformers) from China", gc, floatfmt=",.1f")


L850440 = {
    "8504404000": "Speed drive controllers for motors", "8504406001": "ADP power supply, built-in, <=50 W",
    "8504406007": "ADP power supply, built-in, 50-150 W", "8504406012": "ADP power supply, built-in, 150-500 W",
    "8504406018": "ADP power supply, built-in, >500 W (server PSUs)", "8504407001": "ADP power supply, other, <=50 W",
    "8504407007": "ADP power supply, other, 50-150 W", "8504407012": "ADP power supply, other, 150-500 W",
    "8504407018": "ADP power supply, other, >500 W (incl. IT UPS)", "8504408500": "For telecom apparatus",
    "8504409510": "Rectifier/power supply <=50 W", "8504409520": "Rectifier/power supply 50-150 W",
    "8504409530": "Rectifier/power supply 150-500 W", "8504409540": "Rectifier/power supply >500 W",
    "8504409550": "Other rectifiers", "8504409570": "Inverters (to 2025)", "8504409571": "Inverters <=200 W",
    "8504409573": "Inverters 200-650 W", "8504409575": "Inverters 650 W-20 kW", "8504409577": "Inverters 20-125 kW",
    "8504409578": "Inverters 125 kW-1 MW", "8504409579": "Inverters, other (>1 MW)", "8504409580": "Other static converters (incl. non-IT UPS)",
}


def b2():
    d = us_imports("850440", "2023")
    lab = ylab(d)
    dm = desc_map()
    v = d.pivot_table(index="hs_code", columns="year", values="value_usd", aggfunc="sum")
    c = d[d.partner == "CHN"].pivot_table(index="hs_code", columns="year", values="value_usd", aggfunc="sum")
    sh = (100 * c / v).rename(columns=lab)
    out = sh.copy()
    last_full = "2025"
    out["all origins 2025, USD m"] = v[last_full] / 1e6
    top = d[d.year == last_full].groupby(["hs_code", "partner"]).value_usd.sum().reset_index()
    top["sh"] = 100 * top.value_usd / top.groupby("hs_code").value_usd.transform("sum")
    out["top 3 origins 2025"] = top.sort_values("sh", ascending=False).groupby("hs_code").apply(
        lambda x: ", ".join(f"{p} {s:.0f}%" for p, s in zip(x.partner.head(3), x.sh.head(3))), include_groups=False)
    out.loc["8504.40 total"] = list(100 * c.sum() / v.sum()) + [v[last_full].sum() / 1e6, ""]
    out.insert(0, "description", [L850440.get(i, "") for i in out.index])
    out.to_csv(OUT / "B2_us_850440_china_share.csv")
    md("B2. China's share of US imports of static converters (8504.40) by HTS10, % of value", out, floatfmt=",.1f")


def b3():
    d = us_imports("850760", "2023")
    g = d.groupby("period").agg(value=("value_usd", "sum"), units=("qty", "sum"))
    c = d[d.partner == "CHN"].groupby("period").agg(value=("value_usd", "sum"), units=("qty", "sum"))
    m = pd.DataFrame({"total_usd_m": g.value / 1e6, "china_usd_m": c.value / 1e6, "china_share_value_pct": 100 * c.value / g.value,
                      "china_share_units_pct": 100 * c.units / g.units})
    # non-EV lines only (8507.60.0020 until 2025; .0030 + .0090 after the 2026 split)
    ne = d[~d.hs_code.eq("8507600010")]
    gn, cn = ne.groupby("period").value_usd.sum(), ne[ne.partner == "CHN"].groupby("period").value_usd.sum()
    m["nonEV_total_usd_m"] = gn / 1e6
    m["nonEV_china_share_value_pct"] = 100 * cn / gn
    m.to_csv(OUT / "B3_us_liion_monthly.csv")
    md("B3. US Li-ion imports (8507.60), monthly from 2024: China share", m[m.index >= "202401"], floatfmt=",.1f")
    q = m.copy()
    q["q"] = pd.PeriodIndex(pd.to_datetime(q.index, format="%Y%m"), freq="Q").astype(str)
    dq = d.assign(q=pd.PeriodIndex(pd.to_datetime(d.period, format="%Y%m"), freq="Q").astype(str))
    qq = pd.DataFrame({
        "total_usd_bn": dq.groupby("q").value_usd.sum() / 1e9,
        "china_share_value_pct": 100 * dq[dq.partner == "CHN"].groupby("q").value_usd.sum() / dq.groupby("q").value_usd.sum(),
        "china_share_units_pct": 100 * dq[dq.partner == "CHN"].groupby("q").qty.sum() / dq.groupby("q").qty.sum(),
        "months": dq.groupby("q").period.nunique()})
    md("B3. Same, quarterly", qq, floatfmt=",.1f")
    lines = d.pivot_table(index="hs_code", columns="year", values="value_usd", aggfunc="sum") / 1e9
    lc = d[d.partner == "CHN"].pivot_table(index="hs_code", columns="year", values="value_usd", aggfunc="sum") / 1e9
    md("B3. By HTS10 line: all-origin value USD bn / China share %", pd.concat({"usd_bn": lines, "china_pct": 100 * lc / lines}, axis=1).rename(columns=ylab(d), level=1), floatfmt=",.1f")
    fig, ax = plt.subplots(figsize=(9, 4))
    x = pd.to_datetime(m.index, format="%Y%m")
    ax.plot(x, m.china_share_value_pct, label="China share of value", color="#1f4e79")
    ax.plot(x, m.china_share_units_pct, label="China share of units (No.)", color="#c55a11")
    ax.plot(x, m.nonEV_china_share_value_pct, label="China share of value, non-EV lines", color="#548235", ls=":")
    ax.set_ylim(0, 100); ax.set_ylabel("%"); ax.grid(alpha=0.25); ax.legend(fontsize=8)
    ax.set_title("China share of US lithium-ion battery imports (HTS 8507.60), monthly", loc="left", fontsize=10)
    fig.tight_layout(); fig.savefig(OUT / "B3_liion_share.png", dpi=130); plt.close(fig)


def b4():
    for code in ("722511", "722519", "722611"):
        a = sel("MEX", "M", "A", prefix=code)
        if not len(a):
            continue
        tot = a.groupby("period").agg(value=("value_usd", "sum"), kg=("net_kg", "sum"))
        p = a.pivot_table(index="partner", columns="period", values="value_usd", aggfunc="sum")
        p = p.sort_values(p.columns[-1], ascending=False)
        sh = (100 * p / p.sum()).head(7)
        sh.loc["All origins, USD m"] = tot.value / 1e6
        sh.loc["All origins, kt"] = tot.kg / 1e6
        ch = a[a.partner == "CHN"].groupby("period").agg(value=("value_usd", "sum"), kg=("net_kg", "sum"))
        sh.loc["China, USD m"] = ch.value / 1e6
        sh.loc["China share of tonnes, %"] = 100 * ch.kg / tot.kg
        md(f"B4. Mexico-reported imports of HS {code} by origin: % of value (annual files)", sh, floatfmt=",.1f")
        sh.to_csv(OUT / f"B4_mexico_{code}.csv")
    m = sel("MEX", "M", "M", prefix="722511")
    m["year"] = m.period.str[:4]
    g = m.groupby("year").agg(months=("period", "nunique"), total_usd_m=("value_usd", lambda s: s.sum() / 1e6))
    g["china_usd_m"] = m[m.partner == "CHN"].groupby("year").value_usd.sum() / 1e6
    g["china_share_pct"] = 100 * g.china_usd_m / g.total_usd_m
    md("B4. Cross-check from monthly files (HS 7225.11), incl. 2026 year to date", g, floatfmt=",.1f")


# ---------------------------------------------------------------- C: minerals and components
def c1():
    d = us_imports("850511", "2023")
    c = d[d.partner == "CHN"]
    nd = c[c.hs_code == "8505110070"].groupby("period").agg(ndfeb_usd_m=("value_usd", lambda s: s.sum() / 1e6), ndfeb_units_m=("qty", lambda s: s.sum() / 1e6),
                                                                 ndfeb_tonnes=("net_kg", lambda s: (s.sum() / 1e3) or float("nan")))
    allm = c.groupby("period").agg(all_usd_m=("value_usd", lambda s: s.sum() / 1e6))
    tot = d[d.hs_code == "8505110070"].groupby("period").value_usd.sum() / 1e6
    m = nd.join(allm, how="outer")
    m["ndfeb_all_origins_usd_m"] = tot
    m["china_share_ndfeb_value_pct"] = 100 * m.ndfeb_usd_m / tot
    m.to_csv(OUT / "C1_us_magnets_from_china_monthly.csv")
    md("C1. US imports of sintered NdFeB magnets (8505.11.0070) from China, monthly", m[m.index >= "202401"], floatfmt=",.1f",
       note="Comtrade carries only the first US unit (number of magnets); `ndfeb_tonnes` is blank where Comtrade has no weight.")
    y = m.assign(year=m.index.str[:4])
    base24 = m.loc["202401":"202412", "ndfeb_usd_m"].mean()
    r = pd.DataFrame({"ndfeb_usd_m": m.ndfeb_usd_m, "vs_2024_avg_pct": 100 * (m.ndfeb_usd_m / base24 - 1),
                      "yoy_pct": 100 * (m.ndfeb_usd_m / m.ndfeb_usd_m.shift(12) - 1), "units_yoy_pct": 100 * (m.ndfeb_units_m / m.ndfeb_units_m.shift(12) - 1)})
    md("C1. Same series against 2024: value vs 2024 monthly average, value YoY and unit-count YoY, %", r[r.index >= "202501"].drop(columns="ndfeb_usd_m"), floatfmt="+,.0f")
    ytd = lambda yr, a, b: m.loc[f"{yr}{a:02d}":f"{yr}{b:02d}"]
    cmp_ = pd.DataFrame({k: {"value_usd_m": ytd(k, 1, 7).ndfeb_usd_m.sum(), "units_m": ytd(k, 1, 7).ndfeb_units_m.sum()} for k in ("2024", "2025", "2026")}).T
    md("C1. Jan-Jul comparison, NdFeB from China", cmp_, floatfmt=",.1f")
    # China-reported exports to the US in kg (to 2024-12 monthly; 2025 annual)
    cx = sel("CHN", "X", None, "USA", "850511")
    if len(cx):
        a = cx[cx.freq == "A"].pivot_table(index="hs_code", columns="period", values=["net_kg", "value_usd"], aggfunc="sum")
        a["net_kg"] = a["net_kg"] / 1e3
        a["value_usd"] = a["value_usd"] / 1e6
        md("C1. China-reported exports of 8505.11 to the US, annual: tonnes (net_kg) and USD m", a, floatfmt=",.0f")
        mm = cx[(cx.freq == "M")].groupby("period").net_kg.sum() / 1e3
        md("C1. China-reported exports of 8505.11 to the US, monthly tonnes (Comtrade stops at 2024-12)", mm.to_frame("tonnes").T, floatfmt=",.0f")
    fig, ax = plt.subplots(figsize=(9, 4))
    x = pd.to_datetime(m.index, format="%Y%m")
    ax.bar(x, m.ndfeb_usd_m, width=20, color="#1f4e79", label="value, USD m (left)")
    ax2 = ax.twinx(); ax2.plot(x, m.ndfeb_units_m, color="#c55a11", label="number of magnets, m (right)")
    ax.axvline(pd.Timestamp("2025-04-04"), color="grey", ls="--", lw=0.8)
    ax.set_title("US imports of sintered NdFeB magnets from China (HTS 8505.11.0070); dashed = 4 Apr 2025 controls", loc="left", fontsize=10)
    ax.legend(loc="upper left", fontsize=8); ax2.legend(loc="upper right", fontsize=8); ax.grid(alpha=0.25)
    fig.tight_layout(); fig.savefig(OUT / "C1_magnets.png", dpi=130); plt.close(fig)


def c2():
    dm = desc_map()
    for code, name in (("8112921000", "gallium, unwrought/waste/powder"), ("8112991000", "germanium, wrought/other"), ("811292", "8112.92 all"), ("811299", "8112.99 all")):
        d = us_imports(code, "2023")
        if not len(d):
            continue
        lab = ylab(d)
        kg = d.pivot_table(index="partner", columns="year", values="net_kg", aggfunc="sum")
        q = d.pivot_table(index="partner", columns="year", values="qty", aggfunc="sum")
        v = d.pivot_table(index="partner", columns="year", values="value_usd", aggfunc="sum") / 1e6
        order = v.sum(axis=1).sort_values(ascending=False).index[:8]
        out = pd.concat({"qty (first unit)": q.reindex(order), "USD m": v.reindex(order)}, axis=1).rename(columns=lab, level=1)
        out.loc["All origins"] = list(q.sum()) + list(v.sum())
        md(f"C2. US imports of {code} ({name}) by origin; qty unit = {d.qty_unit.mode().iat[0]}", out, floatfmt=",.2f")
        out.to_csv(OUT / f"C2_us_{code}.csv")


def c3():
    rows = {}
    for code, name in (("8534", "PCBs (8534)"), ("853224", "MLCCs (8532.24)"), ("847330", "Computer parts (8473.30)"),
                       ("847150", "Servers/processing units (8471.50)"), ("847180", "Other ADP units (8471.80)"),
                       ("850511", "Permanent magnets (8505.11)"), ("853669", "Connectors (8536.69)"), ("841459", "Fans (8414.59)"),
                       ("841370", "Centrifugal pumps (8413.70)"), ("280530", "REE metals (2805.30)"), ("284690", "REE compounds (2846.90)")):
        d = us_imports(code, "2023")
        if not len(d):
            continue
        lab = ylab(d)
        tot = d.groupby("year").value_usd.sum()
        sh = (100 * d[d.partner == "CHN"].groupby("year").value_usd.sum() / tot).rename(lab)
        r = sh.to_dict()
        r["all origins 2025, USD bn"] = tot.get("2025", float("nan")) / 1e9
        top = d[d.year == d.year.max()].groupby("partner").value_usd.sum().sort_values(ascending=False)
        r[f"top origins {lab[d.year.max()]}"] = ", ".join(f"{p} {100 * v / top.sum():.0f}%" for p, v in top.head(4).items())
        rows[name] = r
    out = pd.DataFrame(rows).T
    out.to_csv(OUT / "C3_us_china_share.csv")
    md("C3. China's share of US imports, % of value", out, floatfmt=",.1f")
    d = us_imports("8473301180", "2023")
    if len(d):
        md("C3. Note: 8473.30.1180 (printed circuit assemblies for computers, the bulk of 8473.30), China share %",
           (100 * d[d.partner == "CHN"].groupby("year").value_usd.sum() / d.groupby("year").value_usd.sum()).rename(ylab(d)).to_frame("china_pct").T)


def c4():
    rows = []
    for rep in ("MEX", "THA", "VNM", "MYS"):
        for code, name in (("8534", "PCBs"), ("853224", "MLCCs"), ("850511", "Magnets")):
            for y in ("2023", "2024", "2025"):
                m = sel(rep, "M", "A", prefix=code); m = m[m.period == y]
                x = sel(rep, "X", "A", prefix=code); x = x[x.period == y]
                if not len(m) and not len(x):
                    # fall back on mirror: China-reported exports to rep, US-reported imports from rep
                    cm = sel("CHN", "X", "A", rep, code); cm = cm[cm.period == y]
                    um = sel("USA", "M", "M", rep, code); um = um[um.period.str[:4] == y]
                    rows.append({"hub": rep, "line": name, "year": y, "imports_from_china_usd_m": cm.value_usd.sum() / 1e6 or float("nan"),
                                 "china_share_of_imports_pct": float("nan"), "exports_to_us_usd_m": um.value_usd.sum() / 1e6,
                                 "basis": "mirror (China X, US M)"})
                    continue
                mc = m[m.partner == "CHN"].value_usd.sum()
                xu = x[x.partner == "USA"].value_usd.sum()
                rows.append({"hub": rep, "line": name, "year": y, "imports_from_china_usd_m": mc / 1e6,
                             "china_share_of_imports_pct": 100 * mc / m.value_usd.sum() if len(m) else float("nan"),
                             "exports_to_us_usd_m": xu / 1e6, "basis": "hub-reported"})
    r = pd.DataFrame(rows)
    r["china_imports_per_usd_exported_to_us"] = r.imports_from_china_usd_m / r.exports_to_us_usd_m
    r.to_csv(OUT / "C4_subtier.csv", index=False)
    for line in ("PCBs", "MLCCs", "Magnets"):
        p = r[r.line == line].pivot(index="hub", columns="year", values=["imports_from_china_usd_m", "china_share_of_imports_pct", "exports_to_us_usd_m"])
        md(f"C4. Sub-tier, {line}: hub imports from China (USD m), China's share of hub imports (%), hub exports to the US (USD m)", p, floatfmt=",.0f")
    us = us_imports(["8534", "853224", "850511"], "2023")
    us["line"] = us.hs_code.str[:4].map({"8534": "PCBs", "8532": "MLCCs", "8505": "Magnets"})
    p = us[us.partner.isin(["MEX", "THA", "VNM", "MYS", "CHN"])].pivot_table(index=["line", "partner"], columns="year", values="value_usd", aggfunc="sum").rename(columns=ylab(us)) / 1e6
    md("C4. For scale: US-reported imports of the same lines from each hub and from China, USD m", p, floatfmt=",.0f")


def c5():
    j = sel("JPN", "M", "M", "CHN", ["280530", "284690"])
    p = j.pivot_table(index="period", columns="hs_code", values="net_kg", aggfunc="sum").fillna(0) / 1e3
    p.to_csv(OUT / "C5_japan_ree_from_china_monthly_tonnes.csv")
    md("C5. Japan-reported imports from China of rare-earth metals (2805.30) and compounds (2846.90) by 9-digit line, tonnes/month", p[p.index >= "202401"], floatfmt=",.1f")
    a = sel("JPN", "M", "M", prefix=["280530", "284690"])
    a["h"] = a.period.str[:4] + "H" + ((a.period.str[4:].astype(int) - 1) // 6 + 1).astype(str)
    tot = a.pivot_table(index="hs_code", columns="h", values="net_kg", aggfunc="sum")
    ch = a[a.partner == "CHN"].pivot_table(index="hs_code", columns="h", values="net_kg", aggfunc="sum")
    md("C5. China's share of Japan's import tonnage by line and half-year, %", 100 * ch.reindex(tot.index).fillna(0) / tot, floatfmt=",.0f")


# ---------------------------------------------------------------- Census and e-Stat additions
def census():
    c = pd.read_parquet(CLEAN / "census_us_imports.parquet")
    c["q"] = pd.PeriodIndex(pd.to_datetime(c.period, format="%Y%m"), freq="Q").astype(str)
    c["year"] = c.period.str[:4]
    # C1: magnet tonnage
    m = c[c.hs_code == "8505110070"]
    ch, w = m[m.partner == "CHINA"].set_index("period"), m[m.partner == "WORLD"].set_index("period")
    x = pd.DataFrame({"china_tonnes": ch.qty2 / 1e3, "china_usd_m": ch.value_usd / 1e6, "all_origins_tonnes": w.qty2 / 1e3})
    x["china_share_tonnes_pct"] = 100 * x.china_tonnes / x.all_origins_tonnes
    x["china_tonnes_yoy_pct"] = 100 * (x.china_tonnes / x.china_tonnes.shift(12) - 1)
    x["china_vs_2024_avg_pct"] = 100 * (x.china_tonnes / x.loc["202401":"202412", "china_tonnes"].mean() - 1)
    x.to_csv(OUT / "C1_census_ndfeb_tonnes_monthly.csv")
    md("C1 (Census). US imports of sintered NdFeB magnets (8505.11.0070) from China: tonnes, monthly", x[x.index >= "202401"], floatfmt=",.1f")
    ytd = pd.DataFrame({y: {f"Jan-{lab}": x.loc[f"{y}01":f"{y}{mm}", "china_tonnes"].sum() for lab, mm in (("Jul", "07"), ("Aug", "08"))} for y in ("2023", "2024", "2025", "2026")})
    md("C1 (Census). Year-to-date tonnes from China", ytd, floatfmt=",.0f")
    ann = m[m.partner.isin(["CHINA", "WORLD"])].pivot_table(index="year", columns="partner", values="qty2", aggfunc="sum") / 1e3
    md("C1 (Census). Annual tonnes (2026 = Jan-Aug)", ann, floatfmt=",.0f")
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.bar(pd.to_datetime(x.index, format="%Y%m"), x.china_tonnes, width=20, color="#1f4e79")
    ax.axvline(pd.Timestamp("2025-04-04"), color="grey", ls="--", lw=0.8)
    ax.set_ylabel("tonnes / month"); ax.grid(alpha=0.25)
    ax.set_title("US imports of sintered NdFeB magnets from China, tonnes (Census); dashed = 4 Apr 2025 controls", loc="left", fontsize=10)
    fig.tight_layout(); fig.savefig(OUT / "C1_magnets_tonnes.png", dpi=130); plt.close(fig)
    # B3: Li-ion tonnage
    l = c[c.hs_code.str.startswith("850760")]
    def share(d, by):
        w_ = d[d.partner == "WORLD"].groupby(by).agg(t=("qty2", "sum"), v=("value_usd", "sum"))
        c_ = d[d.partner == "CHINA"].groupby(by).agg(t=("qty2", "sum"), v=("value_usd", "sum"))
        return pd.DataFrame({"all_origins_kt": w_.t / 1e6, "china_share_tonnes_pct": 100 * c_.t / w_.t, "china_share_value_pct": 100 * c_.v / w_.v})
    q = share(l, "q")
    q["nonEV_kt"] = share(l[l.hs_code != "8507600010"], "q").all_origins_kt
    q["nonEV_china_share_tonnes_pct"] = share(l[l.hs_code != "8507600010"], "q").china_share_tonnes_pct
    q["months"] = l.groupby("q").period.nunique()
    q.to_csv(OUT / "B3_census_liion_quarterly.csv")
    md("B3 (Census). US Li-ion imports (8507.60): China share of tonnage and of value, quarterly", q[q.index >= "2024Q1"], floatfmt=",.1f")
    mo = share(l, "period")
    mo.to_csv(OUT / "B3_census_liion_monthly.csv")
    md("B3 (Census). Same, monthly from 2025", mo[mo.index >= "202501"], floatfmt=",.1f")
    t2 = l[(l.q == "2026Q2") & (l.partner != "WORLD")].groupby("partner").agg(t=("qty2", "sum"), v=("value_usd", "sum"))
    t2 = (100 * t2 / t2.sum()).sort_values("t", ascending=False).head(6).rename(columns={"t": "share_tonnes_pct", "v": "share_value_pct"})
    md("B3 (Census). Q2 2026 origins", t2, floatfmt=",.1f")
    kg = l[l.partner.isin(["CHINA"]) | ~l.partner.isin(["WORLD", "CHINA"])].assign(o=lambda d: d.partner.eq("CHINA").map({True: "China", False: "Other origins"}))
    uv = kg.groupby(["year", "o"]).agg(v=("value_usd", "sum"), t=("qty2", "sum"))
    md("B3 (Census). Declared value per kg, USD", (uv.v / uv.t).unstack(), floatfmt=",.1f")
    # B1: transformer units at HTS10 incl. 2022, and the 2026 anomaly
    t = c[c.hs_code.str.startswith(("850422", "850423", "850434"))]
    cu = t[t.partner == "CHINA"].pivot_table(index="hs_code", columns="year", values="qty", aggfunc="sum")
    cu["2025 Jan-Oct"] = t[(t.partner == "CHINA") & (t.period >= "202501") & (t.period <= "202510")].groupby("hs_code").qty.sum()
    md("B1 (Census). Units from China by HTS10, including 2022 (2026 = Jan-Aug)", cu, floatfmt=",.0f")
    wu = t[t.partner == "WORLD"].pivot_table(index="hs_code", columns="year", values="qty", aggfunc="sum")
    md("B1 (Census). Units from all origins", wu, floatfmt=",.0f")
    big = t[(t.hs_code == "8504230080") & (t.partner == "CHINA") & (t.year == "2026")].set_index("period")[["qty", "value_usd", "qty2"]]
    big["tonnes_per_unit"] = big.qty2 / 1e3 / big.qty
    big["usd_m_per_unit"] = big.value_usd / 1e6 / big.qty
    md("B1 (Census). >100 MVA transformers from China, 2026 by month: units, value, kg", big, floatfmt=",.1f")
    # C2: gallium check
    g = c[(c.hs_code == "8112921000") & (c.partner == "WORLD")].groupby("year").agg(kg=("qty", "sum"), usd_m=("value_usd", lambda s: s.sum() / 1e6))
    md("C2 (Census). US gallium imports (8112.92.1000), all origins (2026 = Jan-Aug)", g, floatfmt=",.1f")


def estat():
    e = pd.read_parquet(CLEAN / "estat_japan.parquet")
    names = {"280530000": "REE metals", "284690210": "Yttrium oxide", "284690220": "Lanthanum oxide", "284690290": "Other REE compounds",
             "811292990": "8112.92 other unwrought (holds gallium)", "811292910": "Germanium, unwrought", "811299200": "Germanium, other"}
    j = e[(e.flow == "M") & (e.partner == "People's Republic of China") & e.hs_code.isin(names)]
    p = (j.pivot_table(index="period", columns="hs_code", values="qty", aggfunc="sum").fillna(0) / 1e3).rename(columns=names)
    p.to_csv(OUT / "C5_estat_japan_from_china_monthly_tonnes.csv")
    md("C5 (e-Stat). Japan imports from China, tonnes per month, Japan Customs data incl. April and August 2026", p[p.index >= "202501"], floatfmt=",.1f")
    a = e[(e.flow == "M") & e.hs_code.isin(names)].assign(year=lambda d: d.period.str[:4])
    tot = a.pivot_table(index="hs_code", columns="year", values="qty", aggfunc="sum") / 1e3
    chn = a[a.partner == "People's Republic of China"].pivot_table(index="hs_code", columns="year", values="qty", aggfunc="sum") / 1e3
    out = pd.concat({"from China, t": chn, "all origins, t": tot}, axis=1).rename(index=names)
    md("C5 (e-Stat). Annual tonnes (2026 = Jan-Aug)", out, floatfmt=",.0f")
    x = e[(e.flow == "X") & e.hs_code.str.startswith(("370790", "848620", "848690"))]
    x = x.assign(line=x.hs_code.str[:6]).groupby(["line", "period"]).agg(usd_m=("value_usd", lambda s: s.sum() / 1e6), tonnes=("qty", lambda s: s.sum() / 1e3)).reset_index()
    w = x[x.period >= "202601"].pivot(index="period", columns="line", values="usd_m")
    w["370790 tonnes"] = x[x.line == "370790"].set_index("period").tonnes
    md("A (e-Stat). Japan exports to China in 2026 incl. August: USD m by line, and photoresist-line tonnes", w, floatfmt=",.0f")


# ---------------------------------------------------------------- China customs (GACC) 2024-01..2026-08
GACC_GROUPS = {"SME parts (8486.90, all four lines)": ["848690"], "Litho machines (84862031+39)": ["84862031", "84862039"],
               "Photoresist line (37079090)": ["37079090"], "Vacuum pumps (84141000)": ["84141000"], "Valves, other (84818040)": ["84818040"],
               "Flow meters (90261000)": ["90261000"], "Other regulating instruments (90328990)": ["90328990"],
               "Static converters, other (85044099)": ["85044099"], "Other electrical machines (85437099)": ["85437099"],
               "Hard ceramics (69091200)": ["69091200"], "Fused-quartz articles (70200013)": ["70200013"], "O-rings (40169310)": ["40169310"]}


def gacc():
    g = pd.read_parquet(CLEAN / "gacc.parquet")
    m, x = g[g.flow == "M"], g[g.flow == "X"]
    ser = pd.DataFrame({name: m[m.hs_code.str.startswith(tuple(pref))].groupby("period").value_usd.sum() / 1e6 for name, pref in GACC_GROUPS.items()})
    ser.to_csv(OUT / "A1_gacc_china_imports_monthly_usd_m.csv")
    md("A1 (GACC). China-reported imports by month, USD m, 2025-01 to 2026-08", ser[ser.index >= "202501"], floatfmt=",.0f")
    rows = {}
    for name in ser:
        v = ser[name]
        pre, yago, base = v["202601":"202603"], v["202501":"202503"], v["202501":"202512"]
        rows[name] = {"Jan-Mar 2026, USD m": pre.sum(), "vs Jan-Mar 2025, %": 100 * (pre.sum() / yago.sum() - 1),
                      "vs 2025 monthly average, %": 100 * (pre.mean() / base.mean() - 1),
                      "Apr-Aug 2026 vs 2025 monthly average, %": 100 * (v["202604":"202608"].mean() / base.mean() - 1)}
    md("A1 (GACC). Stockpiling test for April 2026 on China's own data", pd.DataFrame(rows).T, floatfmt="+,.0f")
    # A2 parts origins incl. 2026
    p = m[m.hs_code.str.startswith("848690")].assign(y=lambda d: d.period.str[:4])
    sh = p.pivot_table(index="partner", columns="y", values="value_usd", aggfunc="sum")
    tot = sh.sum()
    sh = (100 * sh / tot).reindex(["JPN", "KOR", "USA", "TWN", "SGP", "NLD", "MYS", "DEU"])
    sh.loc["Total, USD m"] = tot / 1e6
    md("A2 (GACC). Origin shares of China's 8486.90 imports, % (2026 = Jan-Aug)", sh, floatfmt=",.1f")
    # A3 litho
    li = m[m.hs_code.isin(["84862031", "84862039"])]
    nl = li[li.partner == "NLD"].groupby("period").agg(units=("qty", "sum"), usd_m=("value_usd", lambda s: s.sum() / 1e6))
    nl["usd_m_per_unit"] = nl.usd_m / nl.units
    nl.to_csv(OUT / "A3_gacc_litho_from_NL_monthly.csv")
    md("A3 (GACC). Dutch-origin lithography machines imported by China, monthly 2025-2026", nl[nl.index >= "202501"], floatfmt=",.1f")
    yr = li[li.partner.isin(["NLD", "JPN"])].assign(y=lambda d: d.period.str[:4]).groupby(["partner", "y"]).agg(units=("qty", "sum"), usd_m=("value_usd", lambda s: s.sum() / 1e6))
    yr["usd_m_per_unit"] = yr.usd_m / yr.units
    for pi, pd_ in ((70, 10), (75, 12), (85, 20)):
        yr[f"implied_immersion_Pi{pi}_Pd{pd_}"] = ((yr.usd_m - yr.units * pd_) / (pi - pd_)).clip(lower=0)
    md("A3 (GACC). Litho machines by origin and year (2026 = Jan-Aug); implied immersion applies to Dutch origin only", yr, floatfmt=",.0f")
    # A4 photoresist
    r = m[(m.hs_code == "37079090")]
    rj = r[r.partner == "JPN"].groupby("period").agg(tonnes=("net_kg", lambda s: s.sum() / 1e3), usd_m=("value_usd", lambda s: s.sum() / 1e6))
    rj["usd_per_kg"] = rj.usd_m * 1e3 / rj.tonnes
    rj["japan_share_of_value_pct"] = 100 * rj.usd_m / (r.groupby("period").value_usd.sum() / 1e6)
    rj.to_csv(OUT / "A4_gacc_photoresist_from_japan_monthly.csv")
    md("A4 (GACC). China imports of 3707.9090 from Japan, monthly 2025-2026", rj[rj.index >= "202501"], floatfmt=",.0f")
    ry = r.assign(y=lambda d: d.period.str[:4]).groupby(["y", "partner"]).agg(t=("net_kg", "sum"), v=("value_usd", "sum")).reset_index()
    ry = ry[ry.partner.isin(["JPN", "KOR", "TWN", "USA"])]
    ry["usd_per_kg"] = ry.v / ry.t
    ry["tonnes"] = ry.t / 1e3
    md("A4 (GACC). 3707.9090 by origin and year (2026 = Jan-Aug): tonnes and USD/kg", ry.pivot(index="partner", columns="y", values=["tonnes", "usd_per_kg"]), floatfmt=",.0f")
    # C1 magnets
    mg = x[x.hs_code == "85051110"]
    us = mg[mg.partner == "USA"].groupby("period").net_kg.sum() / 1e3
    w = mg.groupby("period").net_kg.sum() / 1e3
    jp = mg[mg.partner == "JPN"].groupby("period").net_kg.sum() / 1e3
    c1 = pd.DataFrame({"to_US_tonnes": us, "to_US_yoy_pct": 100 * (us / us.shift(12) - 1), "to_world_tonnes": w, "to_world_yoy_pct": 100 * (w / w.shift(12) - 1),
                       "US_share_pct": 100 * us / w, "to_Japan_tonnes": jp})
    c1.to_csv(OUT / "C1_gacc_china_magnet_exports_monthly.csv")
    md("C1 (GACC). China exports of rare-earth permanent magnets (8505.1110), tonnes", c1, floatfmt=",.0f")
    ytd = pd.DataFrame({y: {"Jan-Jul to US": us[f"{y}01":f"{y}07"].sum(), "Jan-Aug to US": us[f"{y}01":f"{y}08"].sum(), "Jan-Aug to world": w[f"{y}01":f"{y}08"].sum(),
                            "Full year to US": us[f"{y}01":f"{y}12"].sum() if y != "2026" else float("nan")} for y in ("2024", "2025", "2026")})
    md("C1 (GACC). Year-to-date, tonnes", ytd, floatfmt=",.0f")
    # C4 sub-tier 2026
    hubs = ["MEX", "THA", "VNM", "MYS", "USA"]
    for pref, name in (("8534", "PCBs"), ("853224", "MLCCs"), ("850511", "Magnets (all 8505.11)")):
        d = x[x.hs_code.str.startswith(pref) & x.partner.isin(hubs)].assign(y=lambda d_: d_.period.str[:4])
        t = d.pivot_table(index="partner", columns="y", values="value_usd", aggfunc="sum") / 1e6
        t["2025 Jan-Aug"] = d[(d.period >= "202501") & (d.period <= "202508")].groupby("partner").value_usd.sum() / 1e6
        t["2026 vs 2025, Jan-Aug %"] = 100 * (t["2026"] / t["2025 Jan-Aug"] - 1)
        md(f"C4 (GACC). China-reported exports of {name} to assembly hubs and the US, USD m (2026 = Jan-Aug)", t, floatfmt=",.0f")
    # gallium
    ga = x[x.hs_code == "81129290"].assign(y=lambda d: d.period.str[:4])
    t = ga.pivot_table(index="partner", columns="y", values="net_kg", aggfunc="sum")
    t.loc["All destinations"] = t.sum()
    md("C2 (GACC). China exports of unwrought gallium (8112.9290), kg by destination (2026 = Jan-Aug)", t.sort_values("2024", ascending=False), floatfmt=",.0f")


def main():
    for f in (a1, a2, a3, a4, b1, b2, b3, b4, c1, c2, c3, c4, c5, census, estat, gacc):
        MD.append(f"\n## {f.__name__.upper()}\n")
        try:
            f()
        except Exception as e:  # noqa: BLE001  keep going so one thin dataset doesn't hide the rest
            MD.append(f"**FAILED: {type(e).__name__}: {e}**")
            print("FAILED", f.__name__, type(e).__name__, e)
    (OUT / "tables.md").write_text("# Tables generated by scripts/analysis.py\n" + "\n".join(MD))
    print("wrote", OUT / "tables.md")


if __name__ == "__main__":
    main()
