"""G8 on model build 1857fdc1: the FY27 NDAA package (ndaa_fy27_final+retal_tc), single panel, calendar dates; China-alone delay
under reallocation none / floor / mix / full, each with its 80% band. All four states are read from the realloc export
grid-20261209-1857fdc1-realloc (same grid run, --set-model realloc=<s>); its +realloc_none combo is checked against the canonical
export grid-20261209-1857fdc1, and the delays against integration GRID.csv (d4c87443).
usage: g8_ndaa.py OUT_DIR [COMBO]"""

import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import figs as F
from figs import C, qs, frame, finish, year_axis
from figs236 import endticks, labels
from pipeline.paths import data_dir

Q = data_dir() / "qexport"
from build_cfg import CANON, RDIR, RUN, RRUN, BUILD, GRID as _GRID  # one switch (MATCH_BUILD); realloc states in RDIR

STATES = ("none", "floor", "mix", "full")
DIRS = {st: RDIR for st in STATES}
STY = {
    "none": ("#810404", "-", 3.0, 0.16),
    "floor": ("#5C544C", "-", 2.4, 0.12),
    "mix": ("#5C544C", (0, (5, 2)), 2.2, 0.08),
    "full": ("#B9AE9E", "-", 2.4, 0.08),
}
NICE = {"none": "None (default)", "floor": "Floor", "mix": "Mix", "full": "Full"}


GRID = _GRID  # integration GRID.csv (its run_id is checked in numbers_check)


def consistency(states):
    """Package export vs the frozen GRID china-side delay_installed cells, per draw at column cut + h (h = 4, 8 quarters after the
    draw's cut; q12 / q16 fall past end-2030 for draws with cut > 0), p05 / p50 / p95. Returns rows."""
    import pandas as pd

    g = pd.read_csv(GRID, dtype=str, keep_default_na=False)
    rows = []
    for st in states:
        E = F.Export(RDIR) if st != "none" else F.Export(CANON)
        c = "ndaa_fy27_final+retal_tc" + ("" if st == "none" else f"+realloc_{st}")
        if not E.has(c, "delay_china_installed"):
            continue
        a = E.arr(c, "delay_china_installed")
        cut = E.arr(c, "cut").astype(int)
        gc = c
        for h in (4, 8):
            v = a[np.arange(len(cut)), cut + h]
            mine = np.percentile(v, (5, 50, 95))
            cell = g[
                (g.combo == gc)
                & (g.side == "china")
                & (g.axis == "months")
                & (g.line == "delay_installed")
                & (g.horizon == f"q{h}")
                & (g.country == "")
                & (g.sector == "")
            ]
            ref = cell[["p05", "p50", "p95"]].astype(float).iloc[0].values
            rel = float(np.max(np.abs(mine - ref) / np.maximum(np.abs(ref), 1e-9)))
            ab = float(np.max(np.abs(mine - ref)))
            rows.append(
                dict(
                    state=st,
                    horizon=f"q{h}",
                    grid_combo=gc,
                    export=E.m.get("run_id"),
                    mine="/".join(f"{m:.6g}" for m in mine),
                    grid="/".join(f"{m:.6g}" for m in ref),
                    max_rel=rel,
                    max_abs=ab,
                    ok=bool(rel <= 1e-6 or ab <= 1e-9),
                )
            )
    # none: the +realloc_none NDAA combo must equal the plain combo in the canonical export, every shared array
    En, Ec = F.Export(RDIR), F.Export(CANON)
    cn, cp = "ndaa_fy27_final+retal_tc+realloc_none", "ndaa_fy27_final+retal_tc"
    if En.has(cn, "delay_china_installed"):
        keys = sorted(set(np.load(RDIR / cn / f"s{En.m['seeds'][0]}.npz").files) & set(np.load(CANON / cp / f"s{Ec.m['seeds'][0]}.npz").files))
        mx = 0.0
        for k in keys:
            x, y = En.arr(cn, k), Ec.arr(cp, k)
            if x is None or y is None or x.shape != y.shape or not np.issubdtype(x.dtype, np.number):
                continue
            with np.errstate(invalid="ignore"):
                d = np.nanmax(np.abs(x.astype(float) - y.astype(float))) if np.isfinite(x).any() else 0.0
            mx = max(mx, float(d))
            same_nan = np.array_equal(np.isnan(x.astype(float)), np.isnan(y.astype(float)))
            if not same_nan:
                mx = np.inf
        rows.append(
            dict(
                state="none",
                horizon="all arrays",
                grid_combo=f"{cn} (realloc export) vs {cp} (canonical export)",
                export=En.m.get("run_id"),
                mine=f"{len(keys)} shared arrays",
                grid="",
                max_rel="",
                max_abs=mx,
                ok=bool(mx <= 1e-9),
            )
        )
    return rows


def r1(v):
    """Format to one decimal, without a negative zero."""
    t = f"{v:.1f}"
    return "0.0" if t == "-0.0" else t


def main(out, combo="ndaa_fy27_final+retal_tc"):
    """Draw G8 and write its data rows and the consistency check into out."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    R = F.Rows("G8")
    res = {}
    have = list(sys.argv[3:]) or list(STATES)
    for st in have:
        E = F.Export(RDIR)
        cols = E.m["columns"]["delay"]
        xa = np.array([F.dec(v) for v in cols["china_instant"]])
        sel = (xa >= 2027.25 - 1e-9) & (xa <= 2031.0 + 1e-9)
        # the model's own exported delay (D-RS-LAGFIX-02 fixed the lookup at the source; D-RS-FIGSG-01a dropped)
        a, cut, src = E.delay(f"{combo}+realloc_{st}", "delay_china_installed")
        a = a[:, sel]
        q = qs(np.where(np.isfinite(a), a, 0.0))
        res[st] = (xa[sel], q)
        R.add_q(
            "FY27 NDAA package",
            f"China alone, reallocation {st}",
            f"{combo}+realloc_{st}",
            xa[sel],
            q,
            "months",
            a.shape[0],
            src + f" [columns {np.nonzero(sel)[0].min()}..{np.nonzero(sel)[0].max()}; NaN before cut = 0]",
        )
    x = res["none"][0]
    for st in res:
        assert np.allclose(res[st][0], x)
    ye = {y: int(np.argmin(abs(x - (y + 1.0)))) for y in (2028, 2029, 2030)}
    n30 = res["none"][1]["p50"][-1]
    for st in [s_ for s_ in ("floor", "mix", "full") if s_ in res]:
        for y, j in ye.items():
            R.d(
                f"share of the no-reallocation delay removed by {st} at end-{y} (1 - medians)",
                float(1 - res[st][1]["p50"][j] / res["none"][1]["p50"][j]),
                "G8_data p50s",
            )
    nm = {"ndaa_fy27_final+retal_tc": "the FY27 NDAA package", "match_ndaa10323+retal_tc": "FY27 NDAA Sec. 10323"}[combo]
    fl = res["floor"][1]["p50"][-1] if "floor" in res else np.nan
    mx = max([res[s_][1]["p50"][-1] for s_ in ("mix", "full") if s_ in res] or [np.nan])
    fig, axes = frame(
        f"If China moves fab capacity to AI chips, {'the package' if 'package' in nm else nm}'s end-2030 delay falls from {n30:.0f} months to {fl:.0f}, or under {np.ceil(mx):.0f}",
        "Months China's installed AI compute lags its no-new-controls path under " + nm + ", by quarter;\n"
        "median, band 80%. Reallocation states (named, no odds): none (default), floor, mix, full; all four from one export run.\n"
        "China alone: each draw's path is compared with the same draw's no-new-controls path.",
        F.SRC_MODEL + f", model build {BUILD}, run {RUN}" + (" (canonical and realloc exports)" if RRUN != RUN else ""),
        1,
        1,
        right=0.74,
    )
    a = axes[0]
    items = []
    for st, (col, ls, lw, al) in STY.items():
        if st not in res:
            continue
        q = res[st][1]
        a.fill_between(x, q["p10"], q["p90"], color=col, alpha=al, lw=0)
        a.plot(x, q["p50"], color=col, ls=ls, lw=lw, zorder=4)
        items.append((q["p50"][-1], f"{NICE[st]}  {r1(q['p50'][-1])} ({r1(q['p10'][-1])}-{r1(q['p90'][-1])})", col if st != "full" else C.GRAPHITE))
    labels(a, 2031.0, items, 1.3, None)
    year_axis(a, 2027.0, 2031.0)
    a.set_xlim(2027.0, 2031.02)
    endticks(a)
    a.spines["bottom"].set_position(("data", 0))
    a.tick_params(axis="x", pad=14)
    a.set_ylabel("months", color=C.GRAPHITE, fontsize=10)
    finish(fig, axes, out, "G8")
    R.write(out / "G8_data.csv")
    import csv

    cr = consistency(list(res))
    if cr:
        with open(out / "G8_CONSISTENCY.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(cr[0]))
            w.writeheader()
            w.writerows(cr)
    print("wrote G8 states", list(res), {st: round(float(res[st][1]["p50"][-1]), 2) for st in res})
    for r in cr:
        print(r)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "ndaa_fy27_final+retal_tc")
