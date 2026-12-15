"""China's starting stock at the model's t=0 date (deviation D-RS-D1T-01): Q4's stock Monte Carlo read at end-2026.

The model's t=0 is the START of 2027Q1 (core.Grid.year[0] = 2027.0; the tool fleet counts imports up to 2026; step 0's inflow is
2027Q1's output, conv.output_mh100e_q, and 2027Q1's non-fab streams). Q4's "2027Q1" stock readings, which the conv.N_Z0_quarters
rows adopted, are the stock at the END of 2027Q1: end-2026 plus 2027Q1's additions less one quarter's loss
(research/Q4/work/scripts/V_build_stock.py). Read at t=0, they count 2027Q1's additions twice.

This module re-runs Q4's own Monte Carlo (its rows, triangles, seed and draw order, parsed from the script, so the 2027Q1 readings
reproduce Q4's stock_derivations.txt) and reads each draw at both dates: end-2026 = the in-China stock before 2027Q1's additions and
loss, and the offshore rented stock less a quarter of Q6's rented additions (0.3 / 0.65 / 1.3M H100e a year, the rate behind Q4's
2027Q1 offshore row; drawn on its own generator so that Q4's draws are unchanged). Both dates are in quarters of 2027Q1 domestic
output (the model's unit, unchanged). The shift of each reading (2027Q1 P50 less end-2026 P50, in quarters) is what the starting-stock
rows move by, each range whole (census rule point 3, D-RS-D1T-01b: a re-dating is the same evidence at another date, so low,
central and high move together and the width is kept). conv.N_Z0_quarters is the phase-8 union of its handoff, re-dated (7.2|14.2|26.2), with its
phase-6 prior 5|12|40, which is already an end-2026 stock at both ends and stays (D-RS-D1T-01d): 5|14.2|40.

    python -m pipeline.levels.stock0_date [--out validation/restructure/d1t/stock0_date.csv]
"""

from __future__ import annotations

import argparse
import ast
import random
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
Q4_SCRIPT = ROOT / "research" / "Q4" / "work" / "scripts" / "V_build_stock.py"
OFF_ADD_YR = (0.3e6, 0.65e6, 1.3e6)  # Q6's rented additions a year (Q4's 2027Q1 offshore row: "+ 5/12 of a year" of them)
# the readings and the parameter rows that adopted them (Q4-P02..P07)
ROWS = {
    "nz_all": "conv.N_Z0_quarters",
    "nz_china": "conv.N_Z0_quarters.in_china",
    "nz_fu1": "conv.fu.N_Z0_quarters.T1k",
    "nz_fu2": "conv.fu.N_Z0_quarters.T2k",
    "nz_fu10": "conv.fu.N_Z0_quarters.T10k",
    "nz_fu2_china": "conv.fu.N_Z0_quarters.T2k.in_china",
}


def q4_inputs(path: Path = Q4_SCRIPT) -> dict:
    """Q4's literal inputs (V, S, phys, N, the seed) parsed from its script, without running it (it writes files)."""
    tree = ast.parse(path.read_text())
    out = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name in ("V", "S", "phys", "N"):
                out[name] = ast.literal_eval(node.value)
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call) and getattr(node.value.func, "attr", "") == "seed":
            out["seed"] = ast.literal_eval(node.value.args[0])
    return out


def monte_carlo(inp: dict | None = None) -> dict:
    """Per-draw readings at 2027Q1 (Q4's, reproduced) and at end-2026: {reading: [values]} with keys '<k>' and '<k>_end2026'."""
    inp = q4_inputs() if inp is None else inp
    V, S, phys, N = inp["V"], inp["S"], inp["phys"], inp["N"]
    rng, rng_off = random.Random(inp["seed"]), random.Random(20261205)

    def tri(r, lo, c, hi):
        if hi <= lo:
            return c
        return r.triangular(lo, hi, min(max(c, lo), hi))

    def draw_row(r):
        return tri(rng, r[6], r[7], r[8]) * tri(rng, r[9], r[10], r[11])

    def cls(r):
        if r[4] == "smuggled":
            return "smuggled"
        if r[4] == "licensed":
            return "pre2023_nvidia" if r[1] <= "2022-12-31" else "licensed_nvidia"
        return {"Huawei": "huawei", "Cambricon": "cambricon"}.get(r[3], "other_domestic")

    # Q4's script draws three totals (end-2025, mid-2026, end-2026) before the 2027Q1 loop: replay them so the loop's draws match
    for pred in (
        lambda r: r[15] == "stock" and r[1] <= "2025-12-31",
        lambda r: r[15] == "stock" and r[1] <= "2026-08-31",
        lambda r: r[15] in ("stock", "proj"),
    ):
        for _ in range(N):
            for r in V:
                if pred(r):
                    draw_row(r)
    out: dict[str, list] = {}
    add = lambda k, v: out.setdefault(k, []).append(v)  # noqa: E731
    for _ in range(N):
        shares = [{k: tri(rng, *S[k][t]) for k in S} for t in range(3)]
        tot_c, fu = 0.0, [0.0, 0.0, 0.0]
        for r in V:
            if r[15] not in ("stock", "proj"):
                continue
            x = draw_row(r)
            tot_c += x
            for t in range(3):
                fu[t] += x * shares[t][cls(r)]
        dom = tri(rng, 0.30e6, 0.36e6, 0.50e6)
        smug, lic = tri(rng, 0.03e6, 0.09e6, 0.24e6), tri(rng, 0.0015e6, 0.009e6, 0.021e6)
        newq = dom + smug + lic
        loss = tri(rng, *phys)
        end_c, end_fu = tot_c, list(fu)  # end-2026: before 2027Q1's loss and additions
        tot_c = tot_c * (1 - loss) + newq
        fu = [fu[t] * (1 - loss) + newq * shares[t]["huawei"] for t in range(3)]
        off = tri(rng, 1.0e6, 1.64e6, 2.34e6)
        off_end = max(0.0, off - 0.25 * tri(rng_off, *OFF_ADD_YR))
        for sfx, c, f, o in (("", tot_c, fu, off), ("_end2026", end_c, end_fu, off_end)):
            add("all_china" + sfx, c)
            add("all_in" + sfx, c + o)
            add("nz_all" + sfx, (c + o) / dom)
            add("nz_china" + sfx, c / dom)
            for t, nm in enumerate(("1", "2", "10")):
                add(f"fu{nm}_all" + sfx, f[t] + o)
                add(f"nz_fu{nm}" + sfx, (f[t] + o) / dom)
                add(f"nz_fu{nm}_china" + sfx, f[t] / dom)
        add("shift_nz_all", (tot_c + off - end_c - off_end) / dom)
    return out


def corners(inp: dict | None = None) -> dict:
    """Q4's corner envelope of the all-in stock in quarters of 2027Q1 output (every input low, or every input high; the stock's low
    corner over the high output 0.50M, the high over 0.30M), at 2027Q1 (Q4's: 6.1 / 35.0) and at end-2026 (before 2027Q1's loss and
    additions; the offshore corner less a quarter of Q6's additions at the same corner)."""
    inp = q4_inputs() if inp is None else inp
    out = {}
    for which, (iu, ih) in (("low", (6, 9)), ("high", (8, 11))):
        tot = sum(r[iu] * r[ih] for r in inp["V"] if r[15] in ("stock", "proj"))
        dom, oth, loss = {"low": (0.30e6, 0.0315e6, 0.003), "high": (0.50e6, 0.261e6, 0.0005)}[which]
        off = {"low": 1.0e6, "high": 2.34e6}[which]
        add = OFF_ADD_YR[0 if which == "low" else 2]
        den = {"low": 0.50e6, "high": 0.30e6}[which]
        out[which] = {"q1": (tot * (1 - loss) + dom + oth + off) / den, "end2026": (tot + off - 0.25 * add) / den}
    return out


def _q(xs, p):
    xs = sorted(xs)
    return xs[int(p * (len(xs) - 1))]  # Q4's quantile rule


def table(mc: dict | None = None) -> pd.DataFrame:
    """One row per reading: P10 / P50 / P90 at 2027Q1 and at end-2026, and the P50 shift (quarters of 2027Q1 output, or M H100e)."""
    mc = monte_carlo() if mc is None else mc
    rows = []
    for k in [k for k in mc if not k.endswith("_end2026") and not k.startswith("shift")]:
        a, b = mc[k], mc[k + "_end2026"]
        unit = "quarters of 2027Q1 domestic output" if k.startswith("nz_") else "H100e"
        rows.append(
            {
                "reading": k,
                "param": ROWS.get(k, ""),
                "unit": unit,
                **{f"q1_{p}": _q(a, x) for p, x in (("p10", 0.1), ("p50", 0.5), ("p90", 0.9))},
                **{f"end2026_{p}": _q(b, x) for p, x in (("p10", 0.1), ("p50", 0.5), ("p90", 0.9))},
                "shift_p50": _q(a, 0.5) - _q(b, 0.5),
            }
        )
    return pd.DataFrame(rows)


def main(argv=None):
    """Command line: write the starting-stock table."""
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=str(ROOT / "validation" / "restructure" / "d1t" / "stock0_date.csv"))
    a = ap.parse_args(argv)
    t = table()
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    t.to_csv(a.out, index=False, float_format="%.6g")
    with pd.option_context("display.width", 200):
        print(t.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
