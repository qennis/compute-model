"""Independent quantiles from the regenerated per-draw arrays, compared with grid/GRID.csv (read as text -> float) and the manifest."""

import csv
import json
import sys
import numpy as np

S = sys.argv[1]
GRID = sys.argv[2]
MAN = sys.argv[3]
Z = np.load(f"{S}/arr/grid_s12345_n2000.npz")
SEEDS = (1, 2, 3, 4, 5)
MEAS = {"delay_installed": "installed", "delay_in_use_trend": "used_trend", "delay_in_use_flat": "used_flat"}


def arr(key, h):
    """One horizon column of a series, pooled over the seeds."""
    return np.concatenate([Z[f"{key}|s{s}"][:, h] for s in SEEDS])


def stats(v):
    """p05 / p50 / p95 of v by type-7 interpolation."""
    v = np.sort(np.asarray(v, float))
    n = v.size

    def q(p):  # linear interpolation between order statistics (type 7), written out by hand
        x = p * (n - 1)
        i = int(np.floor(x))
        f = x - i
        return float(v[i] + (v[min(i + 1, n - 1)] - v[i]) * f)

    return {"p05": q(0.05), "p50": q(0.5), "p95": q(0.95), "mean": float(v.sum() / n), "share_over_1m": float((v > 1.0 + 1e-9).sum() / n)}


grid = {}
with open(GRID, newline="") as f:
    for r in csv.DictReader(f):
        if r["entry"] == "match_s4281" and r["combo"] == "match_s4281+retal_tc" and r["axis"] == "months" and r["level"] == "diff":
            grid[(r["side"], r["line"], r["horizon"])] = r
rows = []
worst = (0.0, None)
ident = 0.0
for line, m in MEAS.items():
    for h in (8, 16, 28):
        ch, we, rel_model = arr(f"delay_china_{m}", h), arr(f"delay_west_{m}", h), arr(f"relative_{m}", h)
        rel = ch - we  # the relative recomputed here: china - west per draw
        ident = max(ident, float(np.abs(rel - rel_model).max()))
        for side, v in (("china", ch), ("west", we), ("relative", rel)):
            assert v.size == 10000 and np.isfinite(v).all()
            g = grid[(side, line, f"q{h}")]
            for st, x in stats(v).items():
                gv = float(g[st])
                d = abs(x - gv)
                rows.append(
                    {
                        "side": side,
                        "line": line,
                        "horizon": f"q{h}",
                        "stat": st,
                        "rederived": repr(x),
                        "grid": repr(gv),
                        "abs_diff": f"{d:.3e}",
                        "verdict": "PASS" if d <= 1e-9 else "FAIL",
                    }
                )
                if d > worst[0]:
                    worst = (d, (side, line, h, st))
with open(f"{S}/REDERIVE_HEADLINE.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print("cells", len(rows), "fail", sum(r["verdict"] == "FAIL" for r in rows), "largest diff", worst)
print("max |(china - west) - model relative| per draw:", ident)
for r in rows:
    if r["side"] == "relative" and r["line"] == "delay_installed" and r["stat"] in ("p05", "p50", "p95"):
        print(r)
for r in rows:
    if r["verdict"] == "FAIL":
        print("FAIL", r)


# GRID_MANIFEST headline table, this build's rows, checked numerically (not by eye):
#  seeds 1-5 x 2,000 rows against GRID.csv's q16 delay_installed row; seed 1 i<1,000 rows against the regenerated draws
def q7(v, p):
    """The p quantile of v by type-7 interpolation."""
    v = np.sort(np.asarray(v, float))
    x = p * (v.size - 1)
    i = int(np.floor(x))
    return float(v[i] + (v[min(i + 1, v.size - 1)] - v[i]) * (x - i))


KEY = {"china": "delay_china_installed", "west": "delay_west_installed", "relative": "relative_installed"}
PCT = {"p05": 0.05, "p25": 0.25, "p50": 0.5, "p75": 0.75, "p95": 0.95}
man = json.load(open(MAN))
RUN = man["run_id"]
mrows = []
mworst = 0.0
for t in man["headline"]["table"]:
    if t["run"] != RUN:
        continue
    if "i < 1,000" in t["draws"]:
        v = Z[KEY[t["side"]] + "|s1"][:1000, 16]
        src = "regenerated seed 1 i<1000"
        ref = {k: q7(v, p) for k, p in PCT.items()}
        ref["share_over_1m"] = float((v > 1 + 1e-9).sum() / v.size)
    else:
        g = grid[(t["side"], "delay_installed", "q16")]
        src = "GRID.csv q16 delay_installed"
        ref = {k: float(g[k]) for k in ("p05", "p50", "p95", "mean", "share_over_1m") if k in t}
    for k, x in ref.items():
        d = abs(float(t[k]) - x)
        mworst = max(mworst, d)
        mrows.append((t["draws"], t["side"], k, t[k], x, d, src))
        if d > 1e-9:
            print("MANIFEST FAIL", mrows[-1])
    print(
        "manifest row:",
        t["draws"],
        "|",
        t["side"],
        {k: t[k] for k in t if k[0] == "p" or k in ("mean", "share_over_1m")},
        "extra keys not checked:",
        sorted(set(t) - set(ref) - {"run", "role", "date", "draws", "side", "series"}),
    )
print("manifest run", RUN, "cells", len(mrows), "fail", sum(m[5] > 1e-9 for m in mrows), "largest diff", mworst)
for hh in (16, 28):
    for side in KEY:
        print("  grid path seed1 i<1000 q%d" % hh, side, "p50", q7(Z[KEY[side] + "|s1"][:1000, hh], 0.5))
try:
    C = np.load(f"{S}/arr/config_s1_n1000.npz")
    for hh in (16, 28):
        c = C["relative_installed|s1"][:, hh]
        g = Z["relative_installed|s1"][:1000, hh]
        print(
            f"config vs grid, seed 1 x 1000, relative delay_installed q{hh}: config p05/p50/p95",
            np.quantile(c, [0.05, 0.5, 0.95]).tolist(),
            "grid",
            np.quantile(g, [0.05, 0.5, 0.95]).tolist(),
            "paired delta (config-grid) median",
            float(np.median(c - g)),
            "p05/p95",
            np.quantile(c - g, [0.05, 0.95]).tolist(),
            "max abs",
            float(np.abs(c - g).max()),
            "share draws equal",
            float((np.abs(c - g) < 1e-9).mean()),
        )
except FileNotFoundError:
    print("no config npz yet")
