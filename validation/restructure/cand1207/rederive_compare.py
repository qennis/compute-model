"""Quantiles computed independently from the regenerated per-draw arrays, compared with grid/GRID.csv (read as text -> float) and the manifest."""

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
    """Column h of a saved per-draw series, seeds concatenated."""
    return np.concatenate([Z[f"{key}|s{s}"][:, h] for s in SEEDS])


def stats(v):
    """p05, p50, p95, mean and the share over one month of v."""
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
        rel = ch - we  # relative recomputed here: china - west per draw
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
# seed-1 first-1000 lead headline in the manifest (q16 delay_installed)
man = json.load(open(MAN))
for t in man["headline"]["table"]:
    if "grid-2026" in t["run"] or "this" in t.get("role", ""):
        print("manifest row:", {k: t[k] for k in ("run", "role", "draws", "side", "p05", "p50", "p95", "share_over_1m")})
for side, key in (("china", "delay_china_installed"), ("west", "delay_west_installed"), ("relative", "relative_installed")):
    v = Z[f"{key}|s1"][:1000, 16]
    print("seed1 i<1000 q16", side, np.quantile(v, [0.05, 0.25, 0.5, 0.75, 0.95]).tolist(), float((v > 1 + 1e-9).mean()))
    for hh in (16, 28):
        v = Z[f"{key}|s1"][:1000, hh]
        print("  grid path seed1 i<1000 q%d" % hh, side, "p50", float(np.quantile(v, 0.5)))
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
