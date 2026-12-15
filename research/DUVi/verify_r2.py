"""Verifier V's checks of R2's step 3 and 4 work (DUVi-V, pass 2).

Run from the repository root of a checkout of branch duvi-r2 (commit 15fa86a), with its run folders present:
  PYTHONPATH=. python <path to this file> [--rerun]
It reads R2's decomp.py, overlay, run folders and CSVs from the current directory, and prints every check that
research/DUVi/verification_R2.md reports. --rerun also re-runs four configurations and the residual probe (about 30 s).
"""

import argparse
import itertools
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy.stats import norm

B = ["TOOLS", "CONV", "COMPL", "PERF", "SERVICE", "REALLOC", "NONFAB", "STOCK"]
OUTS = ["F_cut", "F_base", "ratio_F", "delay_F_q35", "C_cut", "C_base", "ratio_C", "delay_C_q16", "delay_C_q28", "delay_C_q35"]
# Table 45 (pp.114-115), 2026-2035, P10/P50/P90, as read from the PDF pages: (stockpile, indigenous, banned, pace) by allocation
T45 = {
    "Baseline": [
        ((0, 1, 2), (0, 0, 0), (0, 0, 0), (0, 0, 0)),
        ((1, 1, 2), (0, 0, 0), (0, 0, 0), (0, 1, 1)),
        ((2, 4, 7), (0, 0, 0), (0, 1, 1), (1, 2, 4)),
        ((5, 8, 14), (0, 0, 0), (1, 1, 3), (4, 7, 13)),
        ((8, 12, 22), (0, 0, 0), (2, 3, 5), (9, 16, 29)),
        ((9, 16, 29), (0, 0, 0), (2, 3, 6), (14, 25, 48)),
        ((10, 18, 33), (0, 0, 1), (2, 4, 7), (17, 33, 65)),
        ((11, 19, 38), (0, 1, 3), (2, 4, 8), (22, 42, 86)),
        ((11, 21, 44), (1, 3, 6), (2, 4, 9), (27, 53, 112)),
        ((12, 24, 49), (2, 4, 13), (3, 5, 10), (32, 65, 143)),
    ],
}
T45_2035 = {  # 2035 rows of the other two allocations
    "Mobilization": ((44, 80, 164), (6, 15, 40), (8, 15, 31), (116, 214, 437)),
    "Physical ceiling": ((66, 112, 224), (8, 20, 55), (13, 21, 42), (175, 302, 601)),
}
CEIL_STOCK_P50 = [23, 28, 42, 62, 85, 99, 102, 105, 109, 112]


def lag_years(ban, pace):
    """Years by which the last value of `ban` lags the `pace` path (log-linear interpolation between years)."""
    target, lp = np.log(ban[-1]), np.log(np.maximum(pace, 1e-9))
    for i in range(len(pace) - 1):
        if lp[i] <= target <= lp[i + 1]:
            return (len(pace) - 1) - (i + (target - lp[i]) / (lp[i + 1] - lp[i]))
    return np.nan


def two_piece(q, u):
    lo, mid, hi = (np.log(max(x, 0.05)) for x in q)
    z = norm.ppf(u)
    return np.exp(mid + np.where(z < 0, z * (mid - lo) / norm.ppf(0.9), z * (hi - mid) / norm.ppf(0.9)))


def published():
    print("== 1. The report's counterparts (Table 45, P50 sums), and the same under the other allocations")
    rows = T45["Baseline"]
    ban = np.array([r[0][1] + r[1][1] + r[2][1] for r in rows], float)
    pace = np.array([r[0][1] + r[1][1] + r[3][1] for r in rows], float)
    print(
        f"   Baseline 2035: ban {ban[-1]:.0f}, pace {pace[-1]:.0f}, ratio {ban[-1] / pace[-1]:.3f}, delay {12 * lag_years(ban, pace):.1f} months (log interp.)"
    )
    for k, (s, i, b, p) in T45_2035.items():
        bt = tuple(s[j] + i[j] + b[j] for j in range(3))
        pt = tuple(s[j] + i[j] + p[j] for j in range(3))
        print(f"   {k} 2035: ban {bt}, pace {pt}, ratio of P50s {bt[1] / pt[1]:.3f}")
    # median of the sum if the three components were independent (two-piece log-normal through each P10/P50/P90), 2035 Baseline
    rng = np.random.default_rng(1)
    n = 400_000
    s, i, b, p = (two_piece(q, rng.uniform(1e-6, 1 - 1e-6, n)) for q in rows[-1])
    print(
        f"   2035 Baseline, median of the sum if components were independent: ban {np.median(s + i + b):.1f} (sum of P50s 33), pace {np.median(s + i + p):.1f} (93), ratio {np.median(s + i + b) / np.median(s + i + p):.3f}"
    )
    print("   (if the components move together, the median of the sum equals the sum of the medians: 33 and 93 are the comonotone end)")
    sh = [round(r[0][1] / c, 3) for r, c in zip(rows, CEIL_STOCK_P50, strict=True)]
    print("   implied Baseline AI share of the stockpile (Baseline / ceiling, P50):", sh)


def overlay_checks():
    print("== 2. Overlay arithmetic")
    o = yaml.safe_load(open("research/DUVi/cts_assumptions.yaml"))
    t = o["blocks"]["TOOLS"]["overrides"]
    print("   N_W0", t["litho.N_W0"], "= 249/270/294 + 28 + 56/58/60:", [249 + 28 + 56, 270 + 28 + 58, 294 + 28 + 60])
    print(
        "   M0",
        t["litho.M0"],
        "= 90 / 4; ai_use_growth_q",
        t["fleet.logic.ai_use_growth_q"],
        "= (use2030/use2026)^(1/16)-1:",
        sorted(round((a / b) ** (1 / 16) - 1, 5) for a, b in ((0.45, 0.05), (0.52, 0.10), (0.57, 0.20))),
    )
    p = o["blocks"]["PERF"]["overrides"]
    r1, ls = p["conv.chip_growth_q"][1], p["conv.growth_late_share"][1]
    g = (1 + r1) ** 16 * (1 + r1 * ls) ** 16
    print(f"   PERF central: growth 2027Q1-2035Q1 = {g:.1f}x (per tool, incl. AI-use share)")
    # their per-tool growth 2027 -> 2035 at the ceiling (stock only, P50): 112 / 28; the AI-use part of R2's PERF is 0.72 / 0.10
    print(f"   their ceiling per-tool growth 2027->2035 (Table 45 P50) {112 / 28:.2f}; R2's growth less the AI-use path: {g / (0.72 / 0.10):.2f}")
    print(f"   Baseline share growth implied by R2 (0.72/0.10) {0.72 / 0.10:.1f} vs the published Baseline (24/112)/(1/28) {(24 / 112) / (1 / 28):.1f}")


def runs(rerun):
    print("== 3. Runs: registered configs, outputs and Shapley")
    d = pd.read_parquet("runs/duvi-r2-decomp-1000/outputs/draws.parquet")
    print("   draws.parquet:", len(d), "rows,", d.config.nunique(), "configurations,", sorted(d.groupby("config").size().unique()), "draws each")
    sys.path[:0] = [".", "research/DUVi"]
    import decomp  # R2's harness, read-only

    cfg, overlay, table = decomp.load()
    bad = 0
    for k in range(9):
        for s in itertools.combinations(B, k):
            s = set(s)
            c, t, ban = decomp.build(cfg, overlay, table, s)
            doc = dict(
                config=decomp.config_id(s),
                blocks_at_theirs=sorted(s),
                model=dict(c["model"]),
                overrides=dict(sorted(decomp._changed(table, t).items())),
                ban=ban,
                draws=1000,
            )
            if yaml.safe_load(yaml.safe_dump(doc, sort_keys=False)) != yaml.safe_load(open(f"runs/duvi-r2-decomp-1000/configs/cfg_{decomp.config_id(s)}.yaml")):
                bad += 1
    print("   resolved configs differing from configs/*.yaml:", bad, "of 256")
    if rerun:
        for theirs in (set(B), set(), {"TOOLS", "PERF", "SERVICE"}, {"CONV", "COMPL", "REALLOC", "NONFAB", "STOCK"}):
            df, _ = decomp._task((theirs, 1000))
            ref = d[d.config == decomp.config_id(theirs)].sort_values("draw").reset_index(drop=True)
            num = [c for c in df.columns if df[c].dtype.kind == "f"]
            print(
                f"   re-run {decomp.config_id(theirs)}: max |difference| over {len(num)} columns = {max(float(np.nanmax(np.abs(df[c].to_numpy() - ref[c].to_numpy()))) for c in num)}"
            )
    dc = pd.read_csv("research/DUVi/decomposition.csv")
    for stat in ("median", "mean"):
        agg = d.groupby("config")[OUTS].agg(stat)
        worst = eff = 0.0
        for o in OUTS:
            v = {frozenset(s): agg.loc["".join("O" if b in s else "T" for b in B), o] for k in range(9) for s in itertools.combinations(B, k)}
            phi = dict.fromkeys(B, 0.0)
            perms = list(itertools.permutations(B))
            for order in perms:
                s = frozenset()
                for b in order:
                    phi[b] += v[s | {b}] - v[s]
                    s = s | {b}
            phi = {b: x / len(perms) for b, x in phi.items()}
            eff = max(eff, abs(sum(phi.values()) - (v[frozenset(B)] - v[frozenset()])))
            r = dc[(dc.outcome == o) & (dc.statistic == stat) & dc.block.isin(B)].set_index("block").shapley
            worst = max(worst, max(abs(phi[b] - r[b]) / max(1.0, abs(r[b])) for b in B))
        print(f"   Shapley ({stat}) over all 8! orders: largest relative difference from decomposition.csv {worst:.1e}; efficiency error {eff:.1e}")
    print("   censored delays (share of draws):", d[d.config.isin(["TTTTTTTT", "OOOOOOOO", "OOOOOTOO"])].groupby("config").censored_F_q35.mean().to_dict())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rerun", action="store_true")
    a = ap.parse_args()
    if not Path("research/DUVi/cts_assumptions.yaml").exists():
        sys.exit("run from the root of a duvi-r2 checkout")
    published()
    overlay_checks()
    runs(a.rerun)


if __name__ == "__main__":
    main()
