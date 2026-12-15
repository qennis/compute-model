"""Mirror analysis: does what China reports match what its partners report?

Same toolkit as the gallium project (phase11_common): the symmetric discrepancy index
DI = (M - X) / (M + X), where M is the importer's figure and X the exporter's, the
Fisman-Wei log gap ln(M/X), moving-block-bootstrap confidence intervals, and a bootstrap
test of the shift in DI between consecutive windows.

DI near 0: the two ledgers agree (a CIF/FOB wedge of +0.03 to +0.05 is normal).
DI > 0: the importer records more than the exporter books to that destination
        (third-country routing, or under-reporting by the exporter).
DI < 0: the exporter records more than the importer attributes to that origin.

China side: Comtrade to 2024-12, China customs (GACC) files from 2025-01. A 2025-26 month
is used only if the GACC files cover every 8-digit line that China reported under the
heading in 2024. Partner side: Comtrade tariff-line; Census for US imports; e-Stat extends Japan.
Writes out/mirror_di.csv, out/mirror_monthly.csv, out/mirror_pairs.png.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from common import CLEAN, OUT

WINDOWS_CN_IMPORTS = {"W1 2019-01..2022-09": ("201901", "202209"), "W2 2022-10..2023-09": ("202210", "202309"),
                      "W3 2023-10..2024-12": ("202310", "202412"), "W4 2025-01..latest": ("202501", "202612")}
WINDOWS_CN_EXPORTS = {"pre 2023-01..2025-03": ("202301", "202503"), "shock 2025-04..2025-07": ("202504", "202507"),
                      "post 2025-08..latest": ("202508", "202612")}


# ----------------------------------------------------------------- statistics (as in phase11_common)
def discrepancy_index(M, X):
    M, X = float(np.sum(M)), float(np.sum(X))
    return (M - X) / (M + X) if (M + X) > 0 else np.nan


def log_gap(M, X):
    M, X = float(np.sum(M)), float(np.sum(X))
    return np.log(M / X) if M > 0 and X > 0 else np.nan


def _blocks(n, block, rng):
    k = int(np.ceil(n / block))
    starts = rng.integers(0, max(n - block + 1, 1), size=k)
    return np.concatenate([np.arange(s, min(s + block, n)) for s in starts])[:n]


def block_bootstrap_ci(M, X, fn=discrepancy_index, B=2000, block=3, seed=42, alpha=0.05):
    M, X = np.asarray(M, float), np.asarray(X, float)
    if len(M) < block + 1:
        return (np.nan, np.nan)
    rng = np.random.default_rng(seed)
    stats = [fn(M[i], X[i]) for i in (_blocks(len(M), block, rng) for _ in range(B))]
    return tuple(np.nanquantile(stats, [alpha / 2, 1 - alpha / 2]))


def block_bootstrap_shift(Ma, Xa, Mb, Xb, fn=discrepancy_index, B=2000, block=3, seed=42):
    """CI for fn(window b) - fn(window a), and the share of draws with a positive shift."""
    Ma, Xa, Mb, Xb = (np.asarray(v, float) for v in (Ma, Xa, Mb, Xb))
    if min(len(Ma), len(Mb)) < block + 1:
        return (np.nan, np.nan), np.nan
    rng = np.random.default_rng(seed)
    d = np.array([fn(Mb[j], Xb[j]) - fn(Ma[i], Xa[i])
                  for i, j in ((_blocks(len(Ma), block, rng), _blocks(len(Mb), block, rng)) for _ in range(B))])
    return tuple(np.nanquantile(d, [0.025, 0.975])), float(np.nanmean(d > 0))


# ----------------------------------------------------------------- data
def _load():
    c = pd.read_parquet(CLEAN / "comtrade_tl.parquet")
    c = c[c.freq == "M"]
    g = pd.read_parquet(CLEAN / "gacc.parquet")
    us = pd.read_parquet(CLEAN / "census_us_imports.parquet") if (CLEAN / "census_us_imports.parquet").exists() else None
    jp = pd.read_parquet(CLEAN / "estat_japan.parquet") if (CLEAN / "estat_japan.parquet").exists() else None
    return c, g, us, jp


def gacc_valid_months(c, g, flow, pref) -> tuple[list[str], float]:
    """Months from 2025-01 in which the GACC files cover the heading, and the 2024 value share they cover."""
    a = c[(c.reporter == "CHN") & (c.flow == flow) & c.hs_code.str.startswith(pref) & (c.period.str[:4] == "2024")]
    w = a.groupby("hs_code").value_usd.sum()
    gf = g[(g.flow == flow) & (g.period >= "202501")]
    have = gf[gf.hs_code.isin(w.index)]
    share = w[w.index.isin(have.hs_code.unique())].sum() / w.sum() if w.sum() else np.nan
    batch_months = gf.groupby("batch").period.unique().to_dict()
    code_batch = have.groupby("hs_code").batch.first()
    months = None
    for code in code_batch.index:
        m = set(batch_months[code_batch[code]])
        months = m if months is None else months & m
    return sorted(months or []), share


def china_side(c, g, flow, pref, partner, measure, valid):
    a = c[(c.reporter == "CHN") & (c.flow == flow) & (c.partner == partner) & c.hs_code.str.startswith(pref) & (c.period <= "202412")]
    b = g[(g.flow == flow) & (g.partner == partner) & g.hs_code.str.startswith(pref) & g.period.isin(valid)]
    s = pd.concat([a.groupby("period")[measure].sum(), b.groupby("period")[measure].sum()])
    full = sorted(set(c[(c.reporter == "CHN") & (c.flow == flow) & (c.period <= "202412")].period) | set(valid))
    return s.reindex(full).fillna(0.0)  # a valid month with no rows is a true zero


def partner_side(c, us, jp, partner, flow, pref, measure):
    if partner == "USA" and flow == "M" and us is not None:
        d = us[(us.partner == "CHINA") & us.hs_code.str.startswith(pref)]
        s = d.groupby("period")[{"value_usd": "value_usd", "net_kg": "qty2"}[measure]].sum()
        return s.reindex(sorted(us.period.unique())).fillna(0.0)
    r = c[(c.reporter == partner) & (c.flow == flow)]
    s = r[(r.partner == "CHN") & r.hs_code.str.startswith(pref)].groupby("period")[measure].sum()
    s = s.reindex(sorted(r.period.unique())).fillna(0.0)
    if partner == "JPN" and flow == "X" and jp is not None:  # Japan Customs adds the latest month(s)
        e = jp[(jp.flow == "X") & jp.hs_code.str.startswith(pref)].groupby("period")["value_usd" if measure == "value_usd" else "qty"].sum()
        s = pd.concat([s, e[e.index > s.index.max()]])
    return s


# (label, direction, prefix, partners, measure). "CN_M": China's imports against the partner's exports.
SPECS = [
    ("SME parts 8486.90", "CN_M", ("848690",), ["JPN", "USA", "NLD", "KOR", "SGP", "MYS", "DEU"], "value_usd"),
    ("Fab machines 8486.20", "CN_M", ("848620",), ["JPN", "USA", "NLD", "KOR", "SGP", "MYS", "DEU"], "value_usd"),
    ("Photo chemicals 3707.90", "CN_M", ("370790",), ["JPN", "USA", "KOR"], "value_usd"),
    ("Photo chemicals 3707.90 (kg)", "CN_M", ("370790",), ["JPN", "USA", "KOR"], "net_kg"),
    ("Vacuum pumps 8414.10", "CN_M", ("841410",), ["JPN", "DEU", "USA", "KOR"], "value_usd"),
    ("Magnets 8505.11 (kg)", "CN_X", ("850511",), ["USA", "MEX", "THA", "MYS"], "net_kg"),
    ("Magnets 8505.11", "CN_X", ("850511",), ["USA", "MEX", "THA", "MYS"], "value_usd"),
    ("PCBs 8534", "CN_X", ("8534",), ["USA", "MEX", "THA", "MYS"], "value_usd"),
    ("MLCCs 8532.24", "CN_X", ("853224",), ["USA", "MEX", "THA", "MYS"], "value_usd"),
]


def run() -> tuple[pd.DataFrame, pd.DataFrame]:
    c, g, us, jp = _load()
    rows, monthly = [], []
    for label, direction, pref, partners, measure in SPECS:
        cn_flow, p_flow = ("M", "X") if direction == "CN_M" else ("X", "M")
        windows = WINDOWS_CN_IMPORTS if direction == "CN_M" else WINDOWS_CN_EXPORTS
        valid, cov = gacc_valid_months(c, g, cn_flow, pref)
        for partner in partners:
            cn = china_side(c, g, cn_flow, pref, partner, measure, valid)
            pt = partner_side(c, us, jp, partner, p_flow, pref, measure)
            idx = sorted(set(cn.index) & set(pt.index))
            if not idx:
                continue
            cn, pt = cn[idx], pt[idx]
            M, X = (cn, pt) if direction == "CN_M" else (pt, cn)  # M is always the importer's figure
            monthly.append(pd.DataFrame({"spec": label, "partner": partner, "period": idx, "importer_reported": M.values, "exporter_reported": X.values}))
            prev = None
            for wname, (lo, hi) in windows.items():
                m, x = M[(M.index >= lo) & (M.index <= hi)], X[(X.index >= lo) & (X.index <= hi)]
                if len(m) < 4 or (m.sum() + x.sum()) == 0:
                    continue
                lo_ci, hi_ci = block_bootstrap_ci(m.values, x.values)
                r = {"spec": label, "direction": "China imports vs partner exports" if direction == "CN_M" else "Partner imports vs China exports",
                     "partner": partner, "window": wname, "months": len(m), "last_month": m.index.max(),
                     "importer_reported": m.sum(), "exporter_reported": x.sum(), "ratio_M_over_X": m.sum() / x.sum() if x.sum() else np.nan,
                     "DI": discrepancy_index(m, x), "DI_lo": lo_ci, "DI_hi": hi_ci, "log_gap": log_gap(m, x),
                     "china_2025_26_line_coverage": cov if hi > "202412" else 1.0}
                if prev is not None:
                    (slo, shi), ppos = block_bootstrap_shift(prev[0], prev[1], m.values, x.values)
                    r.update({"shift_vs_prev": r["DI"] - prev[2], "shift_lo": slo, "shift_hi": shi, "p_shift_positive": ppos})
                rows.append(r)
                prev = (m.values, x.values, r["DI"])
    res, mon = pd.DataFrame(rows), pd.concat(monthly, ignore_index=True)
    res.to_csv(OUT / "mirror_di.csv", index=False)
    mon.to_csv(OUT / "mirror_monthly.csv", index=False)
    return res, mon


def plot(mon: pd.DataFrame):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    panels = [("SME parts 8486.90", "USA"), ("SME parts 8486.90", "JPN"), ("Fab machines 8486.20", "NLD"), ("Fab machines 8486.20", "USA"),
              ("Fab machines 8486.20", "SGP"), ("Photo chemicals 3707.90 (kg)", "JPN"), ("Magnets 8505.11 (kg)", "USA"), ("PCBs 8534", "MEX")]
    fig, axes = plt.subplots(4, 2, figsize=(13, 13))
    for ax, (spec, partner) in zip(axes.ravel(), panels):
        d = mon[(mon.spec == spec) & (mon.partner == partner)]
        if not len(d):
            continue
        t = pd.to_datetime(d.period, format="%Y%m")
        scale, unit = (1e3, "t") if "(kg)" in spec else (1e6, "USD m")
        cn_imports = spec.split()[0] in ("SME", "Fab", "Photo", "Vacuum")
        ax.plot(t, d.importer_reported / scale, label="importer's figure" + (" (China)" if cn_imports else f" ({partner})"), color="#1f4e79", lw=1.2)
        ax.plot(t, d.exporter_reported / scale, label="exporter's figure" + (f" ({partner})" if cn_imports else " (China)"), color="#c55a11", lw=1.2)
        ax.set_title(f"{spec}: China and {partner}", loc="left", fontsize=10)
        ax.set_ylabel(f"{unit} / month", fontsize=8); ax.set_ylim(bottom=0); ax.grid(alpha=0.25); ax.legend(fontsize=7)
    fig.suptitle("Mirror pairs: the same flow as recorded by importer and exporter", y=0.995)
    fig.tight_layout(); fig.savefig(OUT / "mirror_pairs.png", dpi=130); plt.close(fig)


if __name__ == "__main__":
    res, mon = run()
    plot(mon)
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 400)
    sc = res.spec.str.contains("kg").map({True: 1e3, False: 1e6})
    show = res.assign(M=res.importer_reported / sc, X=res.exporter_reported / sc)
    print(show[["spec", "partner", "window", "months", "last_month", "M", "X", "DI", "DI_lo", "DI_hi", "shift_vs_prev", "p_shift_positive", "china_2025_26_line_coverage"]].round(2).to_string())
