"""DUVi step 4: Shapley values over the eight blocks, from the per-draw outcomes of research/DUVi/decomp.py.

Run from the repository root:  PYTHONPATH=. python research/DUVi/shapley.py [--run runs/duvi-r2-decomp-1000] [--tag _8b]
Writes research/DUVi/decomposition.csv (Shapley values), research/DUVi/decomposition_configs.csv (the 256 configurations' outcomes:
quantiles over the draws), research/DUVi/published_targets.csv (the report's Table 45 numbers read from the text, Baseline,
Mobilization and Physical ceiling, P50) and, in the run folder, config_summary.csv.

The value function of a configuration is a statistic of an outcome over the 1,000 draws (the median; the mean beside it). The players
are the blocks; a player "joins" when its block is swapped from the report's setting to ours. The Shapley value of a block is its
marginal effect averaged over all orders of swapping; the eight values add up to v(all ours) - v(all theirs) exactly. The residual
is what the swaps do not explain: v(all theirs) - the report's own number for the same quantity (our model on their assumptions
against their model on their assumptions), where the report has one.
"""
import argparse
import itertools
import math
import re
from pathlib import Path

import numpy as np
import pandas as pd

from model import bseries

ROOT = Path(__file__).resolve().parents[2]
TXT = ROOT / "research/Q3/work/CTS_DUV_2026.txt"
BLOCKS = ["TOOLS", "CONV", "COMPL", "PERF", "SERVICE", "REALLOC", "NONFAB", "STOCK"]
OUTCOMES = {
    "F_cut": "China fab-made AI compute added in 2035 under the ban (M H100e a year)",
    "F_base": "the same with no ban (imports continue)",
    "ratio_F": "F_cut / F_base",
    "delay_F_q35": "delay of the fab output path behind the no-ban path at 2035Q4 (months)",
    "C_cut": "China's installed compute at the end of 2035 under the ban (M H100e)",
    "C_base": "the same with no ban",
    "ratio_C": "C_cut / C_base",
    "delay_C_q16": "delay of installed compute at 2030Q4, 16 quarters after the ban (months)",
    "delay_C_q28": "delay of installed compute at 2033Q4, 28 quarters after the ban (months)",
    "delay_C_q35": "delay of installed compute at 2035Q4 (months)",
}


def published():
    """Table 45 (pp.114-115), the Baseline allocation: P50 of each component by year, read from the report's text (the rows of
    the other two allocations wrap over several lines in the text and are not parsed; their headline totals are in HEADLINES)."""
    rows = []
    for line in TXT.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\s*(20\d\d)\s+Baseline\b", line)
        if not m:
            continue
        trip = re.findall(r"(\d[\d,]*)\s*/\s*(\d[\d,]*)\s*/\s*(\d[\d,]*)", line)
        p50 = [float(t[1].replace(",", "")) for t in trip]
        if len(p50) >= 4:
            rows.append(dict(year=int(m.group(1)), scenario="Baseline", stockpile=p50[0], indigenous=p50[1], imports_banned=p50[2], pace_2024_25=p50[3]))
    df = pd.DataFrame(rows).drop_duplicates(["year", "scenario"]).sort_values("year").reset_index(drop=True)
    assert list(df.year) == list(range(2026, 2036)), df
    df["ban_total"] = df.stockpile + df.indigenous + df.imports_banned
    df["pace_total"] = df.stockpile + df.indigenous + df.pace_2024_25
    return df


# The headline numbers of Appendix F as the text states them (pp.108-109; million H100-eq a year in 2035, P10 / P50 / P90).
HEADLINES = [
    ("imports banned, Physical ceiling, total", "87 / 153 / 321", 153, 108),
    ("imports banned, Physical ceiling, from the 2026Q1 stockpile", "66 / 112 / 224", 112, 108),
    ("imports banned, Physical ceiling, from 2026Q2-Q4 imports", "13 / 21 / 42", 21, 108),
    ("imports banned, Physical ceiling, indigenous", "8 / 20 / 55", 20, 108),
    ("2024-2025 pace, Mobilization, total", "166 / 309 / 642", 309, 109),
    ("2024-2025 pace, Physical ceiling, total", "249 / 434 / 877", 434, 109),
    ("Robust imports, Mobilization, total", "204 / 378 / 784", 378, 109),
    ("Robust imports, Physical ceiling, total", "306 / 532 / 1071", 532, 109),
    ("US and allied production, 2035", "422 / 974 / 3566", 974, 108),
]


def published_outcomes(pub):
    """The report's counterparts of F_cut, F_base, ratio_F and delay_F_q35 for each allocation scenario (sums of P50s of the
    components: the median of a sum is not the sum of medians, and the report publishes the total only for Robust imports)."""
    out = {}
    for scen, g in pub.groupby("scenario"):
        g = g.sort_values("year")
        ban, pace = g.ban_total.to_numpy(float), g.pace_total.to_numpy(float)
        if np.isnan(pace).any() or len(g) < 10:           # the Physical ceiling's rows wrap over lines: only the ban total is read
            out[scen] = dict(F_cut=ban[-1])
            continue
        d, _ = bseries.lag(ban[None, :], pace[None, :])
        out[scen] = dict(F_cut=ban[-1], F_base=pace[-1], ratio_F=ban[-1] / pace[-1], delay_F_q35=12.0 * float(d[0, -1]))
    return out


def shapley(v):
    n = len(BLOCKS)
    phi = {}
    for i in BLOCKS:
        rest = [b for b in BLOCKS if b != i]
        tot = 0.0
        for k in range(n):
            w = math.factorial(k) * math.factorial(n - k - 1) / math.factorial(n)
            for S in itertools.combinations(rest, k):
                S = frozenset(S)
                tot += w * (v[S | {i}] - v[S])
        phi[i] = tot
    return phi


def main(run, out_csv, tag=""):
    run = ROOT / run
    d = pd.read_parquet(run / "outputs" / "draws.parquet")
    cfg_of = lambda ours: "".join("O" if b in ours else "T" for b in BLOCKS)         # blocks swapped to ours
    pub = published()
    pub.assign(kind="Table 45, P50 of each component (sum of medians for the totals)", page="114-115").to_csv(
        ROOT / "research/DUVi/published_targets.csv", index=False)
    pd.DataFrame(HEADLINES, columns=["quantity", "p10_p50_p90", "p50", "page"]).to_csv(ROOT / "research/DUVi/published_headlines.csv", index=False)
    pubo = published_outcomes(pub)
    stats = {"median": lambda x: float(np.median(x)), "mean": lambda x: float(np.mean(x))}
    cols = list(OUTCOMES)
    # per-configuration summaries
    g = d.groupby("config")
    summ = []
    for c, x in g:
        row = dict(config=c, **{b: ("ours" if k == "O" else "theirs") for b, k in zip(BLOCKS, c)})
        for o in cols:
            q = np.quantile(x[o], [0.05, 0.5, 0.95])
            row.update({f"{o}_p05": q[0], f"{o}_p50": q[1], f"{o}_p95": q[2], f"{o}_mean": x[o].mean()})
        summ.append(row)
    summ = pd.DataFrame(summ)
    summ.to_csv(ROOT / f"research/DUVi/decomposition_configs{tag}.csv", index=False, float_format="%.6g")
    summ.to_csv(run / "config_summary.csv", index=False, float_format="%.6g")
    rows = []
    for o in cols:
        for sname, f in stats.items():
            val = {}
            for k in range(len(BLOCKS) + 1):
                for S in itertools.combinations(BLOCKS, k):
                    val[frozenset(S)] = f(d.loc[d.config == cfg_of(set(S)), o])
            phi = shapley(val)
            allT, allO = val[frozenset()], val[frozenset(BLOCKS)]
            total = allO - allT
            # the 128 configurations with REALLOC at theirs: the seven-block Shapley at our no-reallocation reading
            val7 = {S: v for S, v in val.items() if "REALLOC" not in S}
            n7 = [b for b in BLOCKS if b != "REALLOC"]
            phi7 = {}
            for i in n7:
                rest = [b for b in n7 if b != i]
                tot = 0.0
                for k in range(len(n7)):
                    w = math.factorial(k) * math.factorial(len(n7) - k - 1) / math.factorial(len(n7))
                    for S in itertools.combinations(rest, k):
                        S = frozenset(S)
                        tot += w * (val7[S | {i}] - val7[S])
                phi7[i] = tot
            total7 = val7[frozenset(n7)] - allT
            for b in BLOCKS:
                rows.append(dict(outcome=o, statistic=sname, block=b, shapley=phi[b], share_of_total=phi[b] / total if total else np.nan,
                                 swap_alone_from_theirs=val[frozenset([b])] - allT, swap_back_from_ours=allO - val[frozenset(BLOCKS) - {b}],
                                 shapley_no_realloc=phi7.get(b, np.nan), share_no_realloc=phi7.get(b, np.nan) / total7 if (total7 and b in phi7) else np.nan,
                                 all_theirs=allT, all_ours=allO, total_change=total, total_change_no_realloc=total7, all_ours_no_realloc=val7[frozenset(n7)]))
            pb = pubo["Baseline"].get(o, np.nan)
            rows.append(dict(outcome=o, statistic=sname, block="RESIDUAL (all theirs, our model, less the report's own number; Baseline allocation)",
                             shapley=allT - pb if not np.isnan(pb) else np.nan, all_theirs=allT, all_ours=allO, total_change=total,
                             published_baseline=pb))
    # per-draw Shapley values (common random numbers: the same draw in every configuration); their mean is the Shapley value of the means
    perdraw = []
    for o in cols:
        wide = d.pivot(index="config", columns="draw", values=o)
        vv = {frozenset(S): wide.loc[cfg_of(set(S))].to_numpy() for k in range(len(BLOCKS) + 1) for S in itertools.combinations(BLOCKS, k)}
        phi = {b: np.zeros(wide.shape[1]) for b in BLOCKS}
        n = len(BLOCKS)
        for b in BLOCKS:
            rest = [x for x in BLOCKS if x != b]
            for k in range(n):
                w = math.factorial(k) * math.factorial(n - k - 1) / math.factorial(n)
                for S in itertools.combinations(rest, k):
                    S = frozenset(S)
                    phi[b] += w * (vv[S | {b}] - vv[S])
        tot = vv[frozenset(BLOCKS)] - vv[frozenset()]
        for b in BLOCKS:
            q = np.quantile(phi[b], [0.05, 0.25, 0.5, 0.75, 0.95])
            perdraw.append(dict(outcome=o, block=b, mean=phi[b].mean(), p05=q[0], p25=q[1], p50=q[2], p75=q[3], p95=q[4],
                                share_of_draws_negative=float((phi[b] < -1e-9).mean()), share_of_draws_positive=float((phi[b] > 1e-9).mean()),
                                total_change_p05_p50_p95=" / ".join(f"{x:.4g}" for x in np.quantile(tot, [0.05, 0.5, 0.95]))))
    pd.DataFrame(perdraw).to_csv(ROOT / f"research/DUVi/decomposition_by_draw{tag}.csv", index=False, float_format="%.6g")
    res = pd.DataFrame(rows)
    res.insert(1, "description", res.outcome.map(OUTCOMES))
    res.to_csv(out_csv, index=False, float_format="%.6g")
    print(res[(res.statistic == "median") & res.block.isin(BLOCKS)].pivot(index="block", columns="outcome", values="shapley").loc[BLOCKS].round(2).to_string())
    print(res[(res.statistic == "median") & res.block.str.startswith("RESIDUAL")][["outcome", "shapley", "all_theirs", "all_ours", "published_baseline", "total_change"]].round(3).to_string())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="runs/duvi-r2-decomp-1000")
    ap.add_argument("--tag", default="", help="suffix of the three output files (e.g. _8b: decomposition_8b.csv, decomposition_configs_8b.csv, "
                    "decomposition_by_draw_8b.csv); the default writes phase 8's files")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    main(a.run, a.out or str(ROOT / f"research/DUVi/decomposition{a.tag}.csv"), a.tag)
