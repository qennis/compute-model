"""A23, A27, A4 and A7 article figures from the runs of a23_a27_states.py and a2_a4_a7.py (D-RS-ARTFIG2-02, -03, -04).

Per-run statistics, 5th-95th percentile over 10,000 model runs; named
reallocation states (Class U) as ranges only; shares of runs labelled as such; basis: China alone, frontier-usable installed compute.

Usage: python validation/restructure/artfig2/src/fig_a23_a27_a4_a7.py A23_DIR A27_DIR A2A4A7_DIR OUT_DIR BUILD
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import artstyle as S  # noqa: E402
from artstyle import C, plt  # noqa: E402

BASIS = f"China alone, {S.packid.stock_words()}"  # stockdef: the 9 Dec wording under a frontier-usable export, else the label


def src(build):
    """The figure source line."""
    return f"ChinaTalk compute model. {S.dated(build)}"


def q(d, key):
    """The keys row named `key`."""
    r = d[d.key == key].iloc[0]
    return r


def pct(v):
    """A share as a whole percentage."""
    return f"{100 * v:.0f}%"


def A23(d: Path, out: Path, build: str):
    """The no-reallocation case only, over time: the delay the package loses with the allied-origin levers off, per run
    (US-only minus package, months; negative = a loss), median and 5-95% by quarter end (a23_series.py)."""
    T = pd.read_csv(d / "A23T_series.csv")
    m = json.loads((d / "A23T_meta.json").read_text())
    n = m["n"]  # noqa: F841 (kept for the caption numbers)
    L = T[T.series == "loss"].sort_values("step")
    title = "Without the allies' levers, the package loses most of its delay"
    sub = (
        "Months of China's AI-compute delay the FY27 NDAA package loses when the Dutch, Japanese, Korean and\n"
        "Singaporean levers are switched off, per run. Static China (no reallocation)."
    )
    fig, (a,) = S.frame(title, sub, S.FOOT, left=0.10, right=0.84)
    x = 2027 + L.step.to_numpy() / 4.0
    S.band(a, x, L.p05, L.p95, C.BLUE, alpha=0.20)
    e = L.iloc[-1]  # a difference from a counterfactual state, so range only
    a.text(x[-1] + 0.05, e.p05, f"5th pct. {S.fmt_months(e.p05)}", va="center", fontsize=10, color=C.GRAPHITE)
    a.text(x[-1] + 0.05, e.p95, f"95th pct. {S.fmt_months(e.p95)}", va="center", fontsize=10, color=C.GRAPHITE)
    a.axhline(0, color=C.INK, lw=1.0)
    a.set_xlim(2027, 2031.0)
    a.set_xticks([2027, 2028, 2029, 2030, 2031])
    a.set_xticklabels(["end-2026", "end-2027", "end-2028", "end-2029", "end-2030"])
    a.set_ylim(min(-15, float(L.p05.min()) - 1), 1)
    a.set_xlabel("quarter end", color=C.GRAPHITE)
    a.set_ylabel("months of delay lost", color=C.GRAPHITE)
    rows = []
    for r in T.itertuples():
        rows.append(
            dict(
                figure="A23",
                panel="over time",
                series={
                    "loss": "delay lost with the allied levers off (US-only minus package)",
                    "pkg": "package delay",
                    "usonly": "package with the allied levers off",
                }[r.series],
                x=r.label,
                x_label=r.label,
                unit="months of China's delay, per run",
                p05=r.p05,
                p25=r.p25,
                p50=r.p50,
                p75=r.p75,
                p95=r.p95,
                n_draws=int(r.n),
                plotted="range only" if r.series == "loss" else False,
                status="final",
                source=f"A23T_series.csv ({m['run_id']})",
            )
        )
    S.finish(fig, [a], out, "A23")
    S.write(rows, out / "A23_data.csv")


def whisker_on_bar(a, y, lo, hi, cap=0.13):
    """A2 whisker that reads on every bar colour (Quinn, 10 Dec: the dark whisker vanished on the dark blue bars): a light core
    with a thin dark edge, drawn above the bar, plus the dashed darker outline (the range rule). Drawing only: values unchanged."""
    from matplotlib import patheffects as pe

    halo = [pe.Stroke(linewidth=3.8, foreground=C.INK), pe.Normal()]
    kw = dict(color="white", solid_capstyle="butt", zorder=5, path_effects=halo)
    a.plot([lo, hi], [y, y], lw=2.0, **kw)
    a.plot([lo, lo], [y - cap, y + cap], lw=1.6, **kw)
    a.plot([hi, hi], [y - cap, y + cap], lw=1.6, **kw)
    a.plot([lo, hi, hi, lo, lo], [y - cap - 0.05, y - cap - 0.05, y + cap + 0.05, y + cap + 0.05, y - cap - 0.05], color=C.INK, zorder=5, **S.OUTLINE)


def A2(v1_csv: Path, out: Path, build: str, keys_dir: Path | None = None):
    """A2 in the shared style: the v1 A2_data.csv layout (rows, labels, out-of-scope rows), the shared style.
    With keys_dir (D-RS-ARTFIG2-11), every modelled row's values are re-read from that run's A2_keys.csv (the key named in the v1 row's
    source); otherwise the v1 values are kept."""
    D = pd.read_csv(v1_csv)
    if keys_dir is not None:
        K = pd.read_csv(keys_dir / "A2_keys.csv").set_index("key")
        for i, r in D.iterrows():
            mk = re.search(r"A2_keys\.csv (\w+)", str(r.source))
            if not mk:
                continue
            k = K.loc[mk.group(1)]
            for q in ("p05", "p25", "p50", "p75", "p95"):
                D.at[i, q] = k[q]
            D.at[i, "n_draws"] = k["n"]
            D.at[i, "source"] = f"A2_keys.csv {mk.group(1)} ({k['run_id']})"
    # the package covers the modelled provisions only; Sec. 10322 is not run alone, its (a) penalty is in the package
    D["x_label"] = D.x_label.str.replace("(all of the above)", "(all modelled provisions)", regex=False)
    m22 = D.series == "enf_ndaa10322"
    D.loc[m22, "status"] = "not run alone; Sec. 10322(a) penalty counted in the package only"
    D.loc[m22, "source"] = "library status out_of_scope run alone; (a) penalty in the package's smuggled reach row"
    title = "Sec. 10323 does most of the work in the FY27 NDAA package"
    sub = (
        "China's AI-compute delay from each provision run alone and from the package. Static China (no\n"
        "reallocation). Bar: median; whisker: 5-95% of model runs."
    )
    fig, axes = S.frame(title, sub, S.FOOT, n_cols=2, sharey=True, left=0.37, right=0.95, wspace=0.12)
    order = list(dict.fromkeys(D.series))
    rows = []
    for a, panel in zip(axes, ("End-2028", "End-2030")):
        P = D[D.panel == panel].set_index("series")
        for k, sid in enumerate(order):
            r = P.loc[sid]
            y = len(order) - 1 - k
            if a is axes[0]:
                a.text(-0.02, y, r.x_label, transform=a.get_yaxis_transform(), ha="right", va="center", fontsize=10.5, color=C.INK)
            if not str(r.status).startswith("ok"):
                a.text(0.2, y, "in the package only (penalty)" if sid == "enf_ndaa10322" else "not modelled", va="center", fontsize=10, color=C.GRAPHITE)
            else:
                big = sid in ("match_ndaa10323", "ndaa_fy27_final")
                a.barh(y, r.p50, color=C.BLUE if big else C.BLUE, alpha=1.0 if big else 0.45, height=0.55, zorder=3)
                whisker_on_bar(a, y, r.p05, r.p95)
                a.text(r.p95 + 0.6, y, S.fmt_months(r.p50), va="center", fontsize=10.5, color=C.INK)
            row = r.to_dict()
            row.update(
                series=sid,
                source=row.get("source", "")
                if keys_dir is not None
                else f"{row.get('source', '')} (restyled from the pack's v1 A2_data.csv; values unchanged)",
            )
            rows.append(row)
        S.ptitle(a, panel)
        a.set_yticks([])
        a.set_xlim(0, 25)
        a.set_xticks([0, 5, 10, 15, 20, 25])
        a.set_ylim(-0.6, len(order) - 0.4)
        a.grid(axis="y", visible=False)
        a.grid(axis="x")
        a.set_xlabel("months of China's delay", color=C.GRAPHITE)
    S.finish(fig, axes, out, "A2")
    S.write(rows, out / "A2_data.csv")


A27_LAB = {
    "goods": "Goods only (tools)",
    "goods_parts": "Goods + spare parts",
    "all": "+ servicing, case by case (the text)",
    "all_svcpod": "+ servicing, presumption of denial",
}


def A27(d: Path, out: Path, build: str):
    """Render A27: MATCH's layers under Sec. 10323."""
    K = pd.read_csv(d / "A27_keys.csv")
    m = json.loads((d / "A27_meta.json").read_text())
    n = m["n"]  # noqa: F841 (kept for the caption numbers)
    st = ["goods", "goods_parts", "all", "all_svcpod"]
    R = {s: q(K, f"layers_{s}_2030") for s in st}
    inc = {
        "goods_parts": q(K, "layers_increment_parts_2030"),
        "all": q(K, "layers_increment_servicing_2030"),
        "all_svcpod": q(K, "layers_increment_svcpod_2030"),
    }
    title = "Under Sec. 10323, parts and servicing more than triple what tools buy"
    sub = (
        "China's end-2030 delay under Sec. 10323 alone as each layer is added; static China. Bars: 5-95% of model runs;\n"
        "median marked for the text as written only. In brackets: the per-run increment from the layer added (5-95%)."
    )
    fig, (a,) = S.frame(title, sub, S.FOOT, left=0.30, right=0.93)
    rows = []
    yy = np.arange(len(st))[::-1]
    for y, s in zip(yy, st):
        r = R[s]
        if s == "all":  # the text as written = the Sec. 10323 headline run: median + 5-95
            a.barh(y, r.p50, color=C.RED, height=0.55)
            S.whisker(a, y, r.p05, r.p95, C.INK)
            lab = f"{S.fmt_months(r.p50)} ({S.fmt_months(r.p05)}-{S.fmt_months(r.p95)})"
        else:  # layer states: range only
            S.range_bar(a, y, r.p05, r.p95, C.RED if s != "all_svcpod" else C.GRAPHITE, width=0.55, alpha=0.55)
            lab = f"{S.fmt_months(r.p05)}-{S.fmt_months(r.p95)}"
        if s in inc:
            i = inc[s]
            lo = S.fmt_months(i.p05)
            lab += f"   ({'' if lo[0] in '<>' else '+'}{lo} to {S.fmt_months(i.p95)})"  # no '+<0.1'
            rows.append(
                dict(
                    figure="A27",
                    panel="increment",
                    series=i.key,
                    x=y,
                    x_label=A27_LAB[s],
                    unit="months, per-run increment",
                    p05=i.p05,
                    p25=i.p25,
                    p50=i.p50,
                    p75=i.p75,
                    p95=i.p95,
                    n_draws=int(i.n),
                    plotted="range only",
                    status="final",
                    source=f"A27_keys.csv ({m['run_id']})",
                )
            )
        a.text(r.p95 + 0.4, y, lab, va="center", fontsize=11, color=C.INK)
        a.text(-0.015, y, A27_LAB[s], transform=a.get_yaxis_transform(), ha="right", va="center", fontsize=12, color=C.INK)
        rows.append(
            dict(
                figure="A27",
                panel="layers",
                series=r.key,
                x=y,
                x_label=A27_LAB[s],
                unit="months behind no new controls, end-2030",
                p05=r.p05,
                p25=r.p25,
                p50=r.p50,
                p75=r.p75,
                p95=r.p95,
                n_draws=int(r.n),
                plotted="median + 5-95" if s == "all" else "range only",
                status="final",
                source=f"A27_keys.csv ({m['run_id']})",
            )
        )
    a.set_yticks([])
    a.set_xlim(0, max(R[s].p95 for s in st) + 9)
    a.grid(axis="x")
    a.grid(axis="y", visible=False)
    a.set_xlabel("months behind China's no-new-controls path, end-2030", color=C.GRAPHITE)
    S.finish(fig, [a], out, "A27")
    S.write(rows, out / "A27_data.csv")


CLS = (("litho", "Lithography", C.RED), ("hbm", "HBM chain", C.BLUE), ("other_logic", "Other logic\n(etch, track)", C.GRAPHITE))


def A4(d: Path, out: Path, build: str):
    """Render A4: the binding constraint by quarter."""
    B = pd.read_csv(d / "A4_bind_by_quarter.csv")
    K = pd.read_csv(d / "A4_A7_keys.csv")
    m = json.loads((d / "A2_A4_A7_meta.json").read_text())
    n = m["n"]
    lb = q(K, "litho_bind_q_ndaa")  # noqa: F841 (kept for the caption numbers)
    title = "Under the package, lithography becomes China's chip limit around 2029"
    sub = "Share of model runs (not a probability) in which each step limits China's AI-chip output, by quarter."
    fig, axes = S.frame(title, sub, S.FOOT, n_cols=2, right=0.80)
    for a_ in axes:
        a_.set_xlabel("quarter (ticks at each Q4)", color=C.GRAPHITE)
    axes[0].set_ylabel("share of model runs", color=C.GRAPHITE)
    axes[1].tick_params(labelleft=False)
    rows = []
    for a, st, ttl in zip(axes, ("nnc", "ndaa"), ("No new controls", "FY27 NDAA package")):
        D = B[B.state == st]
        labs = list(dict.fromkeys(D.quarter))
        x = np.arange(len(labs))
        bottom = np.zeros(len(labs))
        for k, lab, col in CLS:
            v = D[D["class"] == k].set_index("quarter").loc[labs, "share_of_runs"].to_numpy()
            a.fill_between(x, bottom, bottom + v, color=col, alpha=0.75, lw=0, step="mid")
            for j, ql in enumerate(labs):
                rows.append(
                    dict(
                        figure="A4",
                        panel=ttl,
                        series=lab,
                        x=ql,
                        x_label=f"during {ql}",
                        unit="share of model runs, not a probability",
                        p50=v[j],
                        n_draws=n,
                        plotted=True,
                        status="final",
                        source=f"A4_bind_by_quarter.csv ({m['run_id']})",
                    )
                )
            bottom = bottom + v
        S.ptitle(a, ttl)
        a.set_xticks([i for i, l_ in enumerate(labs) if l_.endswith("Q4")])
        a.set_xticklabels([l_[:4] for l_ in labs if l_.endswith("Q4")])
        a.set_ylim(0, 1)
        a.set_xlim(-0.5, len(labs) - 0.5)
        a.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{100 * v:.0f}%"))
    for _k, lab, col in CLS:
        axes[1].plot([], [], color=col, lw=8, alpha=0.75, label=lab)
    axes[1].legend(loc="center left", bbox_to_anchor=(1.02, 0.5), frameon=False, fontsize=11)
    S.finish(fig, axes, out, "A4")
    S.write(rows, out / "A4_data.csv")


def A7(d: Path, out: Path, build: str):
    """Render A7: the HBM-cap lift."""
    B = pd.read_csv(d / "A4_bind_by_quarter.csv")
    K = pd.read_csv(d / "A4_A7_keys.csv")
    m = json.loads((d / "A2_A4_A7_meta.json").read_text())
    n = m["n"]
    ln, lp = (q(K, f"hbm_cap_lift_chip_rate_2030Q4_{s_}").copy() for s_ in ("nnc", "ndaa"))
    for r_ in (ln, lp):
        for c_ in ("p05", "p25", "p50", "p75", "p95"):
            r_[c_] = float(r_[c_])
    title = "Under the package, the HBM chain limits China's chip output less often"
    sub = (
        "Left: share of model runs (not a probability) in which the HBM chain limits China's AI-chip output.\n"
        "Right: per-run change in 2030Q4 AI-chip output with the HBM cap removed; dot: median, bar: 5-95%."
    )
    fig, (a, b) = S.frame(title, sub, S.FOOT, n_cols=2, sharey=False, wspace=0.35)
    rows = []
    for st, lab, col in (("nnc", "No new controls", C.GRAPHITE), ("ndaa", "FY27 NDAA package", C.RED)):
        D = B[(B.state == st) & (B["class"] == "hbm")]
        a.plot(np.arange(len(D)), D.share_of_runs.to_numpy(), color=col, lw=2.6, label=lab)
        for ql, v in zip(D.quarter, D.share_of_runs):
            rows.append(
                dict(
                    figure="A7",
                    panel="HBM binds",
                    series=lab,
                    x=ql,
                    x_label=f"during {ql}",
                    unit="share of model runs, not a probability",
                    p50=v,
                    n_draws=n,
                    plotted=True,
                    status="final",
                    source=f"A4_bind_by_quarter.csv ({m['run_id']})",
                )
            )
    labs = list(B[(B.state == "nnc") & (B["class"] == "hbm")].quarter)
    a.set_xticks([i for i, l_ in enumerate(labs) if l_.endswith("Q4")])
    a.set_xticklabels([l_[:4] for l_ in labs if l_.endswith("Q4")])
    a.set_ylim(0, 1)
    a.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{100 * v:.0f}%"))
    a.legend(frameon=False, fontsize=11, loc="upper right")
    a.set_xlabel("quarter (ticks at each Q4)", color=C.GRAPHITE)
    a.set_ylabel("share of model runs", color=C.GRAPHITE)
    S.ptitle(a, "HBM chain limits output")
    for y, r, lab, col in ((1, ln, "No new controls", C.GRAPHITE), (0, lp, "FY27 NDAA package", C.RED)):
        S.range_bar(b, y, 100 * r.p05, 100 * r.p95, col, width=0.18)
        b.plot(100 * r.p50, y, "o", color=col, ms=10, zorder=5)
        z_ = lambda v: f"{abs(100 * v):.0f}" if abs(100 * v) < 0.5 else f"{100 * v:.0f}"  # noqa: E731  (no "-0")
        b.text(100 * r.p95 + 1, y, f"{z_(r.p50)}% ({z_(r.p05)} to {z_(r.p95)})", va="center", fontsize=11)
        b.text(0.0, y + 0.22, lab, fontsize=11, color=C.INK)
        rows.append(
            dict(
                figure="A7",
                panel="HBM cap lift",
                series=r.key,
                x=y,
                x_label=lab,
                unit="percent, output 2030Q4 cap off / on - 1",
                p05=100 * r.p05,
                p25=100 * r.p25,
                p50=100 * r.p50,
                p75=100 * r.p75,
                p95=100 * r.p95,
                n_draws=int(r.n),
                plotted=True,
                status="final",
                source=f"A4_A7_keys.csv ({m['run_id']})",
            )
        )
    b.set_yticks([])
    b.set_ylim(-0.6, 1.6)
    b.set_xlim(min(0, 100 * min(ln.p05, lp.p05)) - 1, 100 * max(ln.p95, lp.p95) + 18)
    b.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0f}%"))
    b.grid(axis="y", visible=False)
    b.set_xlabel("% change in China's 2030Q4 AI-chip output", color=C.GRAPHITE)
    S.ptitle(b, "Lift with the HBM cap removed, 2030Q4")
    S.finish(fig, [a, b], out, "A7")
    S.write(rows, out / "A7_data.csv")


def main(argv):
    """Usage: A23T_DIR A27_DIR A2A4A7_DIR OUT_DIR BUILD V1_A2_DATA_CSV"""
    d23, d27, d247, out, build = Path(argv[0]), Path(argv[1]), Path(argv[2]), Path(argv[3]), argv[4]
    A2(Path(argv[5]), out, build, d247)
    A23(d23, out, build)
    A27(d27, out, build)
    A4(d247, out, build)
    A7(d247, out, build)


if __name__ == "__main__":
    main(sys.argv[1:])
