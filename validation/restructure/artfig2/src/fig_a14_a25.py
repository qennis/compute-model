"""Grid-state figures (D-RS-ARTFIG2-09), from grid_a3.py's A3G_series.csv (grid-20261209-50709811 exports):
A14 = Sec. 10323 folded by the executive WITH the allies following, curves over time; A25 = the package vs package + H200 release
(static China, no fold), curves plus the per-run difference.

Usage:
    python fig_a14_a25.py A3G_DIR OUT_DIR BUILD
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import artstyle as S  # noqa: E402
from artstyle import C  # noqa: E402

TICKS = ([2027, 2028, 2029, 2030, 2031], ["end-2026", "end-2027", "end-2028", "end-2029", "end-2030"])
NAMES = {
    "fold_allies": "Sec. 10323 folded by the executive, allies following",
    "fold_us": "Sec. 10323 folded by the executive, US only",
    "s10323": "Sec. 10323 alone",
    "pkg_h200": "Package + H200 stock released",
    "pkg": "FY27 NDAA package",
    "d_allies_minus_fold_us": "allies following minus US-only fold (per run)",
    "d_s10323_minus_fold_allies": "Sec. 10323 alone minus the fold with allies (per run)",
    "d_s10323_minus_fold_us": "Sec. 10323 alone minus the US-only fold (per run)",
    "d_pkg_h200_minus_pkg": "package + H200 minus package (per run)",
}


def xs(T):
    """Calendar x (years) of each series step."""
    return 2027 + T.step.to_numpy() / 4.0


def timeaxis(a, ylabel):
    """The shared quarter-end x axis and the y label."""
    a.set_xlim(2027, 2031.0)
    a.set_xticks(TICKS[0])
    a.set_xticklabels(TICKS[1])
    a.set_xlabel("quarter end", color=C.GRAPHITE)
    a.set_ylabel(ylabel, color=C.GRAPHITE)


def rows_for(T, fig, panel, plotted, src):
    """_data.csv rows of one series."""
    out = []
    for r in T.itertuples():
        out.append(
            dict(
                figure=fig,
                panel=panel,
                series=NAMES[r.series],
                x=r.label,
                x_label=r.label,
                unit="months of China's delay, per run",
                p05=r.p05,
                p25=r.p25,
                p50=r.p50,
                p75=r.p75,
                p95=r.p95,
                n_draws=int(r.n),
                plotted=r.series in plotted,
                status="final",
                source=src,
            )
        )
    return out


def A14(T, m, out):
    """Render A14."""
    g = {k: T[T.series == k].sort_values("step") for k in T.series.unique()}
    e = {k: v[v.step == 16].iloc[0] for k, v in g.items()}
    title = "Even with allies following, an executive fold barely moves the delay"
    sub = (
        "Months China's AI compute runs behind its no-new-controls path; bands: 5-95% of model runs (ranges only).\n"
        "Static China (no reallocation); China's side only."
    )
    fig, (a, b) = S.frame(title, sub, S.FOOT, n_cols=2, sharey=False, left=0.07, right=0.985, wspace=0.50, width_ratios=[1.45, 1])
    x = xs(g["s10323"])
    S.band(a, x, g["s10323"].p05, g["s10323"].p95, C.RED, alpha=0.14)
    S.band(a, x, g["fold_allies"].p05, g["fold_allies"].p95, C.BLUE, alpha=0.24)
    for k, col, ls in (("fold_us", C.GRAPHITE, (0, (3, 2))), ("pkg", C.INK, (0, (1, 1.5)))):
        for q in ("p05", "p95"):
            a.plot(x, g[k][q], color=col, lw=1.3, ls=ls)
    labs = [
        ("pkg", "Whole package\n(dotted edges)", C.INK),
        ("s10323", "Sec. 10323 alone\n(red band)", C.RED),
        ("fold_us", "Fold, US only\n(dashed edges)", C.GRAPHITE),
        ("fold_allies", "Fold, allies\nfollowing (blue band)", C.BLUE),
    ]
    a.text(2031.1, 17.0, "end-2030, 5-95%:", fontsize=10.5, color=C.GRAPHITE, va="top", clip_on=False)
    for i, (k, lab, col) in enumerate(labs):
        a.text(
            2031.1,
            15.8 - 2.4 * i,
            f"{lab}\n{S.fmt_months(e[k].p05)}-{S.fmt_months(e[k].p95)} months",
            fontsize=10.5,
            color=col,
            va="top",
            clip_on=False,
            linespacing=1.2,
            fontweight="bold" if k == "fold_allies" else "normal",
        )
    timeaxis(a, "months behind no new controls")
    a.set_ylim(-0.6, 17)
    d = {k: v[v.step == 16].iloc[0] for k, v in g.items() if k.startswith("d_")}
    nofold = d["d_s10323_minus_fold_allies"].share_zero
    b.axis("off")
    txt = [
        ("Why the fold moves so little", dict(fontsize=13, fontweight="bold", color=C.INK)),
        (f"1. No fold in {S.fmt_pct(nofold)} of runs. There the\n    fold case is Sec. 10323 unchanged.", {}),
        (
            f"2. In fold runs the US gives back only\n    part: 30% of goods, 60% of servicing.\n"
            f"    In those runs the fold with allies takes\n    {S.fmt_months(m['fa_fold_runs_p05'])}-{S.fmt_months(m['fa_fold_runs_p95'])} months "
            f"off the\n    end-2030 delay (5-95% of fold runs).",
            {},
        ),
        (
            f"3. Following allies ease Dutch and\n    Japanese rules only, in {S.fmt_pct(m['allies_share_of_fold_runs'])} of fold\n"
            "    runs. Korea and Singapore (HBM\n    bonding) stay on; at covered fabs\n    only servicing eases.",
            {},
        ),
    ]
    if "split" in m:  # q4fa_split.py's per-run Shapley on the same build (the parity with the export is checked in main)
        sp = m["split"]
        txt.append(
            (
                "One way to split the remaining delay (means):\n"
                f"{S.fmt_months(sp['total'])} months = allied rules still on {S.fmt_months(sp['A'])}\n+ no fold {S.fmt_months(sp['P'])} "
                f"+ partial US relief {S.fmt_months(sp['R'])}\n"
                f"+ timing {S.fmt_months(sp['T'])} + allies following {S.fmt_months(sp['E'])}.\nPer-run Shapley split, fold with allies following;\nparts rounded, so they may not add exactly.",
                dict(color=C.GRAPHITE, fontsize=10.5),
            )
        )
    y = 1.0
    for t, kw in txt:
        b.text(0.0, y, t, transform=b.transAxes, va="top", ha="left", fontsize=kw.pop("fontsize", 11), linespacing=1.3, **({"color": C.INK} | kw))
        y -= 0.06 + 0.056 * t.count("\n")
    src = f"A3G_series.csv ({m['run_id']}, seeds 1-5, n {m['n']})"
    rows = rows_for(
        T[T.series.isin(["fold_allies", "fold_us", "s10323", "pkg", "d_allies_minus_fold_us", "d_s10323_minus_fold_allies", "d_s10323_minus_fold_us"])],
        "A14",
        "over time",
        {"fold_allies", "fold_us", "s10323", "pkg"},
        src,
    )
    for r in rows:
        r["plotted"] = "range only" if r["plotted"] else False
    S.finish(fig, [a], out, "A14")
    S.write(rows, out / "A14_data.csv")


def A25(T, m, out):
    """Render A25."""
    g = {k: T[T.series == k].sort_values("step") for k in ("pkg", "pkg_h200", "d_pkg_h200_minus_pkg")}
    D = g["d_pkg_h200_minus_pkg"]
    d27, d30 = D.loc[D.p05.idxmin()], D[D.step == 16].iloc[0]  # the widest quarter (the band's lowest edge) and end-2030
    title = "The H200 release cuts the delay most at end-2027, little by 2030"
    sub = (
        "Left: months China's AI compute runs behind its no-new-controls path (ranges only); right: the per-run change\n"
        "from the release. Bands: 5-95% of model runs (ranges only). Static China (no reallocation), no executive fold."
    )
    fig, (a, b) = S.frame(title, sub, S.FOOT, n_cols=2, sharey=False, left=0.08, right=0.95, wspace=0.22)
    x = xs(g["pkg"])
    S.band(a, x, g["pkg"].p05, g["pkg"].p95, C.RED, alpha=0.12)
    S.band(a, x, g["pkg_h200"].p05, g["pkg_h200"].p95, C.ORANGE, alpha=0.16)
    for k, lab, col, yy in (("pkg", "FY27 NDAA package", C.RED, 16.0), ("pkg_h200", "Package + H200\nstock released", C.ORANGE, -0.6)):
        a.text(2027.1 if k == "pkg" else 2027.95, yy, lab, fontsize=11.5, color=col, fontweight="bold", va="top")
    a.axhline(0, color=C.INK, lw=0.8)
    timeaxis(a, "months behind no new controls (below 0: ahead)")
    a.set_ylim(-3.6, 17.5)
    S.ptitle(a, "China's delay")
    S.band(b, x, D.p05, D.p95, C.ORANGE, alpha=0.18)
    b.axhline(0, color=C.INK, lw=1.0)
    for r, lab, dx in ((d27, d27.label, 0.15), (d30, "end-2030", -0.75)):
        xx = 2027 + r.step / 4.0
        b.annotate(
            f"{lab}:\n{S.fmt_months(r.p05)} to {S.fmt_months(r.p95)}",
            (xx, r.p05),
            xytext=(xx + dx, r.p05 - 0.45),
            fontsize=11,
            color=C.INK,
            arrowprops=dict(arrowstyle="-", color=C.GRAPHITE, lw=0.8),
        )
    timeaxis(b, "months of delay, release minus package")
    b.set_ylim(-4.2, 0.8)
    b.set_yticks([-4, -3, -2, -1, 0])
    S.ptitle(b, "Change from the release, per run")
    src = f"A3G_series.csv ({m['run_id']}, seeds 1-5, n {m['n']})"
    rows = rows_for(T[T.series.isin(list(g))], "A25", "over time", set(g), src)
    for r in rows:
        r["plotted"] = "range only"
    S.finish(fig, [a, b], out, "A25")
    S.write(rows, out / "A25_data.csv")


def fold_run_stats(exp):
    """Per-run statistics of the allied fold versus Sec. 10323 at end-2030 (for the captions)."""
    L = lambda c: np.concatenate([np.load(f"{exp}/{c}/s{s}.npz")["delay_china_installed"][:, 16] for s in range(1, 6)])  # noqa: E731
    fa, fu, s = L("match_ndaa10323_fold_allies+retal_tcf"), L("match_ndaa10323_fold+retal_tcf"), L("match_ndaa10323+retal_tc")
    f = np.abs(s - fa) > 1e-9
    y = (s - fa)[f]
    return dict(
        fa_mean=float(fa.mean()),
        fa_fold_runs_p50=float(np.median(y)),
        fa_fold_runs_p05=float(np.quantile(y, 0.05)),
        fa_fold_runs_p95=float(np.quantile(y, 0.95)),
        fold_share=float(f.mean()),
        allies_share_of_fold_runs=float((np.abs(fu - fa) > 1e-9).mean() / f.mean()),
    )


def main(argv):
    """Render A14 and A25."""
    d, out, build = Path(argv[0]), Path(argv[1]), argv[2]  # noqa: F841 (build is in the captions)
    out.mkdir(parents=True, exist_ok=True)
    T = pd.read_csv(d / "A3G_series.csv")
    m = json.loads((d / "A3G_meta.json").read_text())
    m |= fold_run_stats(m["export_dir"])
    sh = d / "q4fa_shapley.csv"
    if sh.exists():
        Q = pd.read_csv(sh)
        fa = np.concatenate([np.load(f"{m['export_dir']}/match_ndaa10323_fold_allies+retal_tcf/s{s}.npz")["delay_china_installed"][:, 16] for s in range(1, 6)])
        gap = float(np.max(np.abs(Q.fold_allies.to_numpy() - fa)))
        if gap > 1e-9:
            raise SystemExit(f"q4fa_shapley.csv does not reproduce the export's fold_allies end-2030 delay (max gap {gap:g})")
        if float(np.max(np.abs(Q[[f"phi_{i}" for i in "PTRAE"]].sum(axis=1) - Q.fold_allies))) > 1e-9:
            raise SystemExit("Shapley values do not add up to the run's delay")
        m["split"] = {i: float(Q[f"phi_{i}"].mean()) for i in "PTRAE"} | {"total": float(Q.fold_allies.mean()), "parity_gap": gap}
    (out / "A14_fold_run_stats.json").write_text(json.dumps(m, indent=1))
    A14(T, m, out)
    A25(T, m, out)


if __name__ == "__main__":
    main(sys.argv[1:])
