"""A11 / A12: West value added lost if both truce suspensions end, by industry (A11) and by economy (A12).

"Both lapse" is the registered neither-renewed reading (D-RS-A2-04, D438-z9a): library/retaliations/rv2_neither_{leaky,strict}_Tc3,
each a per-draw SUM of two engine states, not a composed run:
    leaky  = S2_tolerated (October 2025 package returns, rerouting tolerated) + C0_S1_tolerated (US-only Ga/Ge/Sb ban returns)
    strict = S2_policed + C0_S4_policed_relabel_ev (third-country routes policed)
The S2 term is read at draw (s, i), the C0 term at ((s mod 5) + 1, i) (econ/west_econ/entries.py plan / seed_for). The terms are
resolved from the library at run time, not hard-coded. Contract variant Tc3 (pro rata for 3 months), case LINESUB-sub (the headline).

Inputs (no model run): per-draw arrays V2_SECTORS_DRAWS_LINESUB-sub.npz of
    S2_*  in ~/match_data/retal_v2_runs/d438/runs_c_z10f_floor002_lfp237/seed<s>/   (the LFP237 rerun, engine b115381)
    C0_*  in ~/match_data/retal_v2_runs/d438/runs_c_z10f_floor002/seed<s>/          (unchanged by LFP237)
Check: the per-draw West total equals the grid draw file ~/match_data/lfp237/draws_lfp237.npz (rv2_neither_<r>_Tc3|output_va/...)
exactly, the array behind grid part a2-rv2-floor002-lfp237-05c8907d14ad (restructure/lfp237 98a6372d).
Windows: year_1 = the first 12 months after each suspension ends (2027), year_2 the next 12 (2028); "24 months" = year_1 + year_2
per draw. Industry = the engine's line_sector; "other" = the West total minus the shown industries, per draw.

usage: python validation/restructure/artfig/src/a11_a12_truce.py OUT_DIR"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

LANE = Path(__file__).resolve().parents[1]
REPO = LANE.parents[2]
sys.path[:0] = [str(LANE / "src"), str(REPO)]
from artstyle import C, SRC_MODEL, finish, frame, nolabel, ptitle, range_bar, write  # noqa: E402
from matplotlib.colors import to_rgb  # noqa: E402
from matplotlib.ticker import MaxNLocator  # noqa: E402
from pipeline.paths import data_dir  # noqa: E402

D438 = data_dir() / "retal_v2_runs/d438"
ROOT = {
    "S2_tolerated": D438 / "runs_c_z10f_floor002_lfp237",
    "S2_policed": D438 / "runs_c_z10f_floor002_lfp237",
    "C0_S1_tolerated": D438 / "runs_c_z10f_floor002",
    "C0_S4_policed_relabel_ev": D438 / "runs_c_z10f_floor002",
}
REF = data_dir() / "lfp237/draws_lfp237.npz"
RUN_ID = "a2-rv2-floor002-lfp237-05c8907d14ad"
BUILD = "98a6372d"  # the grid part built from these runs (retaliation engine b115381)
TAG = "_LINESUB-sub"
SEEDS = (1, 2, 3, 4, 5)
READINGS = [("leaky", "Leaky: rerouting tolerated"), ("strict", "Strict: third-country routes policed")]
COUNTRIES = [("US", "US"), ("JP", "Japan"), ("KR", "South Korea"), ("NL", "Netherlands"), ("TW", "Taiwan")]
N_IND = 8
Q = (5, 25, 50, 75, 95)
Y1_C, CUM_C = C.BLUE, "#9AA9DE"


def terms(reading):
    """The two engine states summed for one 'both lapse' reading, from the library plan of rv2_neither_<reading>_Tc3."""
    from econ.west_econ import entries as E
    from library.loader import load_library

    p = E.plan(load_library(ctx=E.context()), f"rv2_neither_{reading}_Tc3")
    assert p["tc"] == "Tc3"
    return p["terms"]


def draws(reading):
    """Per-draw arrays (10,000 seed-major) for one reading: total / by country / by sector, year_1 and year_2."""
    tm = terms(reading)
    out = {}
    for s in SEEDS:
        acc = {}
        for st, sh in tm:
            z = np.load(ROOT[st] / f"seed{((s % 5) + 1) if sh else s}" / st / f"V2_SECTORS_DRAWS{TAG}.npz")
            ls, bc = z["line_sector"].astype(str), z["block_country"].astype(str)
            for w in ("year_1", "year_2"):
                L, B = z[f"Tc3/headline/{w}"], z[f"block/Tc3/headline/{w}"]
                assert np.allclose(L.sum(1), B.sum(1), atol=1e-6)  # lines nest in blocks: sectors add to the total
                add = {f"ALL/{w}": B.sum(1)}
                for c in set(bc):
                    add[f"cty:{c}/{w}"] = B[:, bc == c].sum(1)
                for sec in set(ls):
                    add[f"sec:{sec}/{w}"] = L[:, ls == sec].sum(1)
                for k, v in add.items():
                    acc[k] = acc.get(k, 0) + v
        for k, v in acc.items():
            out.setdefault(k, []).append(np.broadcast_to(v, (2000,)))
    out = {k: np.concatenate(v) for k, v in out.items() if len(v) == len(SEEDS)}
    ref = np.load(REF)
    for w in ("year_1", "year_2"):
        d = np.abs(out[f"ALL/{w}"] - ref[f"rv2_neither_{reading}_Tc3|output_va/{w}/ALL"]).max()
        assert d < 1e-6, (reading, w, d)
        for c, _ in COUNTRIES:
            r = ref[f"rv2_neither_{reading}_Tc3|output_va/{w}/{c}"]
            assert np.abs(out.get(f"cty:{c}/{w}", 0) - r).max() < 1e-6, (reading, c, w)
    for k in [k for k in out if k.endswith("/year_1")]:
        b = k[: -len("/year_1")]
        out[f"{b}/cum"] = out[k] + out.get(f"{b}/year_2", 0)
    return out, tm


def q(a):
    """5th / 25th / 50th / 75th / 95th percentiles of a per-draw array."""
    return np.percentile(a, Q)


def sig2(v):
    """A number to two significant figures, as text."""
    if v == 0:
        return "0"
    from math import floor, log10

    d = max(0, 1 - int(floor(log10(abs(v)))))
    r = round(v, -int(floor(log10(abs(v)))) + 1)
    return f"{r:,.{d if abs(r) < 10 else 0}f}"


def money(v):
    """US$ million as text: $<x>M, or $<x>bn from 1,000 up."""
    return f"${sig2(v / 1000)}bn" if v >= 1000 else f"${sig2(v)}M"


def main(out: Path):
    """Render A11 and A12 (and their range-only variants) and write the data and number files to `out`."""
    D, T = {}, {}
    for r, _ in READINGS:
        D[r], T[r] = draws(r)
    refz = np.load(REF)
    EX = {
        st: refz[f"rv2_{st}_Tc3|output_va/year_1/ALL"]
        for st in ("S2_tolerated", "C0_S1_tolerated", "S2_policed", "C0_S4_policed_relabel_ev", "S0q_squeezed", "S4_policed")
    }
    EX2 = {st: refz[f"rv2_{st}_Tc3|output_va/year_1/ALL"] + refz[f"rv2_{st}_Tc3|output_va/year_2/ALL"] for st in EX}
    secs = sorted({k.split("/")[0][4:] for r in D for k in D[r] if k.startswith("sec:")})
    secs = [x for x in secs if x != "other"]  # C0's US other_uses line: no industry row, shown as its own row
    # ranked on year 1 (Jan-Dec 2027), the larger median of the two readings (one horizon, stated)
    rank = sorted(secs, key=lambda s: -max(np.median(D[r].get(f"sec:{s}/year_1", np.zeros(1))) for r in D))
    top = rank[:N_IND]
    for r in D:
        for w in ("year_1", "cum"):
            D[r][f"sec:rest/{w}"] = D[r][f"ALL/{w}"] - sum(D[r].get(f"sec:{s}/{w}", 0) for s in top + ["other"])
            assert D[r][f"sec:rest/{w}"].min() > -1e-6
    src = f"{SRC_MODEL}, retaliation engine runs runs_c_z10f_floor002_lfp237 (S2) and runs_c_z10f_floor002 (C0), grid part {RUN_ID}"
    rows, nums = [], []

    def stat_row(fig, panel, series, x, xl, a, plotted="p05-p95 only", status="ok", source=""):
        p = q(a)
        rows.append(
            dict(
                figure=fig,
                panel=panel,
                series=series,
                x=x,
                x_label=xl,
                unit="$M (2025 prices)",
                p05=p[0],
                p25=p[1],
                p50=p[2],
                p75=p[3],
                p95=p[4],
                n_draws=len(a),
                plotted=plotted,
                status=status,
                source=source or src,
            )
        )
        return p

    def num(key, quantity, state, date, unit, a, srccol):
        p = q(a)
        nums.append(
            dict(
                key=key,
                quantity=quantity,
                scenario_state=state,
                date=date,
                unit=unit,
                p05=p[0],
                p25=p[1],
                p50=p[2],
                p75=p[3],
                p95=p[4],
                n_draws=len(a),
                run_id=RUN_ID,
                source_column=srccol,
            )
        )

    def panel_fig(fig_id, cats, keyf, title, subtitle, colors=None):
        """Range only (named states, Class U): each bar spans the 5th-95th percentile; dark = first 12 months, light = first 24.
        x = 0 axis line on both breakdown panels; no context side panel (its numbers are in the caption /
        numbers_A11_A12.csv). colors: one hue per category (A12: per economy); default ChinaTalk blue."""
        fig, axes = frame(
            title,
            subtitle,
            "ChinaTalk compute model; runs and code in caption",
            n_cols=2,
            sharey=True,
            left=0.22,
            right=0.965,
            wspace=0.10,
            top=0.625,
            bottom_pad=0.045,
        )
        ymax = 0
        for a, (r, lab) in zip(axes, READINGS):
            y = np.arange(len(cats))[::-1].astype(float)
            for i, (c, cl) in enumerate(cats):
                col = colors[i] if colors else C.BLUE
                for w, dy, alpha, wl in (("year_1", 0.19, 0.85, "first 12 months"), ("cum", -0.19, 0.32, "first 24 months")):
                    arr = D[r].get(keyf(c, w), np.zeros(10000))
                    p = stat_row(fig_id, lab, f"{cl} | {wl}", c, cl, arr, plotted="p05-p95 only")
                    range_bar(a, y[i] + dy, p[0], max(p[4], p[0] + 1e-9), col, width=0.34, alpha=alpha, zorder=3)
                    ymax = max(ymax, p[4])
            a.set_yticks(y, [cl for _, cl in cats])
            t1, tc = q(D[r]["ALL/year_1"]), q(D[r]["ALL/cum"])
            ptitle(a, f"{lab}\nWest total, 12 months: {money(t1[0])} to {money(t1[4])}\n24 months: {money(tc[0])} to {money(tc[4])}", color=C.INK)
            a.title.set_fontsize(11)
            a.grid(axis="x")
            a.grid(axis="y", visible=False)
            a.axvline(0, color=C.INK, lw=1.4, zorder=5)
            a.set_xlabel("US$ million, 2025 prices", fontsize=11, color=C.GRAPHITE)
            nolabel(a, "y")
        for a in axes:
            a.set_xlim(-ymax * 0.02, ymax * 1.04)
            a.xaxis.set_major_locator(MaxNLocator(5))
            a.xaxis.set_major_formatter(lambda v, _: f"{v:,.0f}")
        axes[1].tick_params(labelleft=False)
        from matplotlib.patches import Patch

        g = C.GRAPHITE if colors else C.BLUE  # the legend swatches in the bars' own colour (A11 blue)
        pre = ("Darker: ", "Lighter: ") if colors else ("", "")
        fig.legend(
            handles=[
                Patch(facecolor=(*to_rgb(g), 0.85), edgecolor=g, label=f"{pre[0]}first 12 months (2027)".capitalize()),
                Patch(facecolor=(*to_rgb(g), 0.32), edgecolor=g, label=f"{pre[1]}first 24 months (2027-28)".capitalize()),
            ],
            loc="lower right",
            bbox_to_anchor=(0.965, 0.045),
            ncol=2,
            fontsize=10.5,
            handlelength=1.4,
            frameon=False,
        )
        finish(fig, list(axes), out / "figures", fig_id)

    # ---- A11 by industry
    cats = [(s, s[0].upper() + s[1:]) for s in top] + [("other", "US uses, no industry row*"), ("rest", "All other industries")]
    lead = [s for s in top[:3]]
    A11_TITLE = f"A truce collapse hits {lead[0]}, {lead[1]} and {lead[2]} hardest"
    if len(A11_TITLE) > 70:
        A11_TITLE = f"A truce collapse hits {lead[0]} and {lead[1]} hardest"
    SUB = "; bars span the 5th-95th percentile of 10,000 runs.\nFull truce collapse: both packages lapse. Two enforcement states, never blended."
    panel_fig("A11", cats, lambda c, w: f"sec:{c}/{w}", A11_TITLE, "West value added lost, by industry" + SUB)
    # ---- A12 by economy: one hue per economy; red is kept for China
    panel_fig(
        "A12",
        COUNTRIES,
        lambda c, w: f"cty:{c}/{w}",
        "Who loses most from a truce collapse depends on enforcement",
        "Value added lost, by economy" + SUB,
        colors=[C.BLUE, C.GOLD, C.GREEN, C.ORANGE, C.CORAL],
    )
    # ---- numbers
    for r, lab in READINGS:
        state = f"both truce suspensions end ({r}): rv2_neither_{r}_Tc3 = " + " + ".join(f"{st}@seed+{sh}" for st, sh in T[r])
        num(
            f"tc_both_{r}_y1",
            "West value added lost, first 12 months after the suspensions end (~Jan-Dec 2027)",
            state,
            "2027",
            "$M",
            D[r]["ALL/year_1"],
            f"draws_lfp237.npz rv2_neither_{r}_Tc3|output_va/year_1/ALL",
        )
        num(
            f"tc_both_{r}_y2",
            "West value added lost, months 13-24",
            state,
            "2028",
            "$M",
            D[r]["ALL/year_2"],
            f"draws_lfp237.npz rv2_neither_{r}_Tc3|output_va/year_2/ALL",
        )
        num(
            f"tc_both_{r}_cum2028",
            "West value added lost, cumulative to ~end-2028 (first 24 months; per-draw sum of years 1 and 2)",
            state,
            "2027-28",
            "$M",
            D[r]["ALL/cum"],
            "V2_SECTORS_DRAWS block/Tc3/headline year_1 + year_2",
        )
        Y1 = "first 12 months after the suspensions end (~Jan-Dec 2027)"
        CU = "cumulative, first 24 months (~Jan 2027-end 2028; per-draw sum of years 1 and 2)"
        for c, cl in COUNTRIES:
            for w, dl, wl, tag in (("year_1", "2027", Y1, "y1"), ("cum", "2027-28", CU, "cum2028")):
                a = D[r].get(f"cty:{c}/{w}", np.zeros(10000))
                num(f"tc_both_{r}_{tag}_{c}", f"{cl} value added lost, {wl}", state, dl, "$M", a, f"V2_SECTORS_DRAWS block_country=={c!r}")
                num(
                    f"tc_both_{r}_{tag}_share_{c}",
                    f"{cl} share of the West's loss, {wl} (per draw)",
                    state,
                    dl,
                    "share",
                    a / D[r][f"ALL/{w}"],
                    "per-draw ratio",
                )
        for i, s_ in enumerate(top[:5]):
            for w, dl, wl, tag in (("year_1", "2027", Y1, "y1"), ("cum", "2027-28", CU, "cum2028")):
                a = D[r][f"sec:{s_}/{w}"]
                num(
                    f"tc_both_{r}_{tag}_ind{i + 1}",
                    f"industry #{i + 1} by first-12-month (2027) median ({s_}): loss, {wl}",
                    state,
                    dl,
                    "$M",
                    a,
                    f"V2_SECTORS_DRAWS line_sector=={s_!r}",
                )
                num(
                    f"tc_both_{r}_{tag}_ind{i + 1}_share",
                    f"industry #{i + 1} ({s_}): share of the West's loss, {wl} (per draw)",
                    state,
                    dl,
                    "share",
                    a / D[r][f"ALL/{w}"],
                    "per-draw ratio",
                )
    # the two contract-timing alternatives (registered states rv2_neither_<r>_Tc0 / _Tcinf, same runs; draw file)
    for r_, _ in READINGS:
        for tc, tl in (("Tc0", "contracts re-traded on day 1"), ("Tcinf", "contracts fixed all year")):
            num(
                f"tc_both_{r_}_y1_{tc}",
                f"West value added lost, first 12 months, both truce suspensions end ({r_}), {tl}",
                f"rv2_neither_{r_}_{tc}",
                "2027",
                "$M",
                refz[f"rv2_neither_{r_}_{tc}|output_va/year_1/ALL"],
                f"draws_lfp237.npz rv2_neither_{r_}_{tc}|output_va/year_1/ALL",
            )
    for st, lab in (
        ("S2_tolerated", "October 2025 package alone, leaky"),
        ("C0_S1_tolerated", "US-only ban alone, leaky"),
        ("S2_policed", "October 2025 package alone, strict"),
        ("C0_S4_policed_relabel_ev", "US-only ban alone, strict"),
        ("S0q_squeezed", "other option: licence squeeze (texts renewed)"),
        ("S4_policed", "other option: crackdown (texts lapse + policing)"),
    ):
        num(
            f"tc_part_{st}_y1",
            f"West value added lost, first 12 months: {lab}",
            st,
            "2027",
            "$M",
            EX[st],
            f"draws_lfp237.npz rv2_{st}_Tc3|output_va/year_1/ALL",
        )
        num(
            f"tc_part_{st}_cum2028",
            f"West value added lost, first 24 months: {lab}",
            st,
            "2027-28",
            "$M",
            EX2[st],
            f"draws_lfp237.npz rv2_{st}_Tc3|output_va/year_1 + year_2/ALL",
        )
    # US less than JP and KR: per-draw shares of draws (not probabilities)
    for r, _ in READINGS:
        us, jp, kr = (D[r][f"cty:{c}/year_1"] for c in ("US", "JP", "KR"))
        for k, a in (("jp_gt_us", jp > us), ("kr_gt_us", kr > us)):
            nums.append(
                dict(
                    key=f"tc_both_{r}_y1_share_draws_{k}",
                    quantity=f"share of draws with {k.replace('_gt_', ' > ')} (first 12 months; a share of model runs, not a probability)",
                    scenario_state=r,
                    date="2027",
                    unit="share of draws",
                    p50=a.mean(),
                    n_draws=len(a),
                    run_id=RUN_ID,
                    source_column="per-draw comparison",
                )
            )
    write(rows, out / "figures" / "A11_A12_all.csv")
    import pandas as pd

    df = pd.DataFrame(rows)
    for f in ("A11", "A12"):
        df[df.figure == f].to_csv(out / "figures" / f"{f}_data.csv", index=False)
    (out / "figures" / "A11_A12_all.csv").unlink()
    pd.DataFrame(nums).to_csv(out / "numbers_A11_A12.csv", index=False)
    print("top industries:", top)
    print("terms:", T)
    for n in nums:
        if n["key"].endswith(("_y1", "_cum2028")) or "share_draws" in n["key"]:
            print(n["key"], {k: round(n.get(k, float("nan")), 3) for k in ("p05", "p50", "p95")})


if __name__ == "__main__":
    main(Path(sys.argv[1]))
