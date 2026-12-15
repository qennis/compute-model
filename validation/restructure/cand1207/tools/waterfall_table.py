"""WATERFALL.csv from the evaluations of waterfall.py (D-RS-GRID-41). Steps in the registered order, each the sum of its chain links."""

from __future__ import annotations

import subprocess

import numpy as np
import pandas as pd
from waterfall import END, PX1_SMOKE, QS, REPO, START

C9E2_TABLE = "runs/p6-c9e2eca0895e/slice_p-central_op-defect/headline_table5.csv"
SIDES = ("relative", "china", "west")
SER = {"relative": "relative_installed", "china": "delay_china_installed", "west": "delay_west_installed"}
UNHELD_PARTS = ("26558c5c", "config", (("scarce_life_held", False), ("west_binding_total", "parts")))
UNHELD = ("26558c5c", "config", (("scarce_life_held", False),))


def K(c, path="config", sets=()):
    """An evaluation key: (commit, path, flag settings)."""
    return (c, path, tuple(sets))


# the chain in evaluation order (chronological; flag splits inside their merge), as (key) nodes; links are consecutive nodes
NODES = [
    K(START),
    K("fee97cfb"),
    K("483b31f8"),
    K("4b3e634d"),
    K("0a00206d"),
    K("36d552e6"),
    K("8ec2cd16"),
    K("9528b78d"),
    K("6e02193b"),
    K("7af3d316"),
    K("42aad771"),
    K("8a8468ac"),
    K("be03411e"),
    K("4a7ee2ad"),
    K("5124e0a9"),
    K("d41509ef"),
    K("1e992264"),
    K("d6528374"),
    K("717d5cde"),
    K("77a0c153", sets=(("fleet_wear", "anchored"),)),
    K("77a0c153"),
    K("373529db"),
    K("61b83cb8"),
    K("4ca3efd7"),
    UNHELD_PARTS,
    UNHELD,
    K("26558c5c"),
    K(END),
    K(END, "grid"),
]

# step -> (label, D-numbers, the nodes each of its links ends at, note)
STEPS = [
    (
        "1",
        "West core: stock-and-flow, min of the power and supply paths (lane C2 code, then the default at the int-westcore merge)",
        "D-RS-C2-01..07, D-RS-C2-09, D-RS-C2-14, D-RS-C2-15, D-RS-C2-16 (WC)",
        ["fee97cfb", "483b31f8", "4b3e634d", "0a00206d", "8ec2cd16", "5124e0a9"],
        "C2's commits before the merge leave the default (west_core buildout) and are zero or near it; the merge 5124e0a9 makes stockflow the default",
    ),
    (
        "2a",
        "Fleet wear: shared -> anchored (B4w flag, then B4a's anchored rule)",
        "D-RS-B4W-01..05, D-RS-B4A-01, D-RS-B4A-02, D-RS-B4A-03/03a",
        ["d41509ef", ("77a0c153", (("fleet_wear", "anchored"),))],
        "B4w (d41509ef) adds the flag at default shared; the anchored link is B4a's merge 77a0c153 evaluated at fleet_wear anchored (fleet_wear_anchored_v1)",
    ),
    (
        "2b",
        "Fleet wear: anchored -> consistent (B4a default)",
        "D-RS-B4A-04, D-RS-B4A-05, D-RS-B4A-06, D-RS-INT-20",
        ["77a0c153"],
        "77a0c153 at its default (consistent) against the same commit at anchored",
    ),
    (
        "3",
        "D1t: t=0 re-dated to end-2026 (conv.N_Z0_quarters 16 -> 14.2, conv.fu.N_Z0_quarters.T*), then its top ends",
        "D-RS-D1T-01, D-RS-D1T-01a..d, D-RS-D1T-02, D-RS-D1T-03",
        ["1e992264", "d6528374"],
        "1e992264 is the int-grid merge that carried int-d1t at 3bb820d6 (its param rows); d6528374 the int-d1t merge (01b-d's top ends)",
    ),
    (
        "4",
        "Floor 0.02 (allocator sigma floor)",
        "D-RS-A2-06, D438-z10g",
        [],
        "zero by construction: econ/west_econ's allocator floor, not read by the months engine; no commit in the chain changes a config-path input for it, and the grid path (library entries) equals the config path at e4e38eff bit for bit",
    ),
    ("5", "PX1: West sales rows on NVIDIA's own statements (west_core.sales.*, sales_scale on our series)", "D-RS-PX1-01..07, D-RS-INT-24", ["4ca3efd7"], ""),
    (
        "6a",
        "fix2: its other changes (flags held at the rule before), with px1c (USD -> B300e conversion rows, merged at ed42fe2f before fix2)",
        "D-RS-FIX2-02, D-RS-FIX2-03, D-RS-FIX2-03b, D-RS-PX1-08",
        [UNHELD_PARTS[0:1] + (UNHELD_PARTS[2],)],
        "26558c5c with scarce_life_held false and west_binding_total parts, against 4ca3efd7; the link also spans px1c's merge ed42fe2f",
    ),
    ("6b", "fix2: binding ratio (west_binding_total parts -> power)", "D-RS-FIX2-01, D-RS-FIX2-01a", [UNHELD[0:1] + (UNHELD[2],)], ""),
    ("6c", "fix2: scarce_life_held (false -> true)", "D-RS-FIX2-03a", ["26558c5c"], ""),
    ("7", "Sobol fold (left-fold sums)", "D-RS-INT-23", ["61b83cb8"], ""),
    (
        "8",
        "PX2 / PX3 value changes (PX2: litho.N_W0 330|390|420 -> 325|390|445, the only value change; its litho_cn.vintage.* rows changed reason text only; PX3: no config-path input)",
        "D-RS-PX2-01..06, D-RS-INT-22, D-RS-PX3-01..05",
        ["373529db"],
        "PX3's merge 383e65ba leaves model/, params/ and configs/toy.yaml unchanged (zero by construction)",
    ),
    ("9a", "Other: C2's west.gate0 widened 0.08|0.13|0.34", "D-RS-C2-G0, D-RS-C2-08", ["36d552e6"], ""),
    ("9b", "Other: B1's node:<n>:<j> key and west.v2s rows (read by B1's runs only)", "D-RS-B1-01..07", ["9528b78d"], ""),
    ("9c", "Other: E1's expert interview (service.local_cover / local_lag_q widened; D-HC-E1-06 chain claim)", "D-HC-E1-01..07", ["6e02193b", "be03411e"], ""),
    ("9d", "Other: B4's China usd lines (rest_cost rows moved to econ)", "D-B4-01..04", ["7af3d316"], ""),
    ("9e", "Other: E2's fade_form / fleet_takeover (default off) and D-RS-E2-3", "D-RS-E2-1, D-RS-E2-2, D-RS-E2-3", ["42aad771", "8a8468ac"], ""),
    ("9f", "Other: A3 merge (teardown key written, takeover_no_unlock)", "D-RS-INT-A3-01..04, D-RS-A3-09", ["4a7ee2ad"], ""),
    (
        "9g",
        "Other: PT primary-source re-rates (h100e_per_b300e 2.5 -> 2.52653, litho_cn.vintage.2023)",
        "D-RS-PT-01..05",
        ["717d5cde"],
        "change in the p50 below 1e-5; 61.6% of draws move, the largest by 0.0024 months",
    ),
    (
        "9h",
        "Other: after fix2 to the frozen grid's commit (test fixes, check-file merge)",
        "D-RS-INT-26, D-RS-INT-27",
        [END],
        "no config-path input changes after 26558c5c",
    ),
    (
        "9i",
        "Other: the grid's reading (library entries, params_resp, shared draw index with the A1 module rows) vs the config path",
        "D-RS-GRID-01..03, D-RS-A1-03, SPEC_v1 s2",
        [(END, "grid")],
        "same commit e4e38eff",
    ),
]


def _node(x):
    if isinstance(x, str):
        return K(x)
    if len(x) == 2 and x[1] == "grid":
        return K(x[0], "grid")
    return K(x[0], "config", x[1])


def load(scratch, key, seeds, n):
    """An evaluation's delay series per side, seeds concatenated."""
    c, path, sets = key
    tag = f"{c[:8]}_{path}" + "".join(f"_{k}-{v}" for k, v in sorted(sets)) + f"_n{n}_s{''.join(map(str, seeds))}"
    d = np.load(scratch / "npz" / f"{tag}.npz")
    return {side: np.concatenate([d[f"{side}_s{s}"] for s in seeds]) for side in SIDES}


def c9e2_ref():
    """The canonical run p6-c9e2eca0895e's published p50 per side and horizon."""
    t = subprocess.run(["git", "-C", str(REPO), "show", f"{END}:{C9E2_TABLE}"], capture_output=True, text=True, check=True).stdout
    from io import StringIO

    df = pd.read_csv(StringIO(t))
    df = df[(df.regime == "hold") & (df.policy == "none") & (df.allied == "M") & (df.retaliation == "TC")]
    return {(s, q): float(df[(df.series == SER[s]) & (df.q_since_cut == q)].p50.iloc[0]) for s in SIDES for q in QS}


def grid_ref():
    """The frozen grid's headline p50 per side and horizon."""
    t = subprocess.run(["git", "-C", str(REPO), "show", f"{END}:grid/GRID.csv"], capture_output=True, text=True, check=True).stdout
    from io import StringIO

    df = pd.read_csv(StringIO(t), usecols=["combo", "side", "axis", "line", "horizon", "p50"])
    df = df[(df.combo == "match_s4281+retal_tc") & (df.axis == "months") & (df.line == "delay_installed")]
    return {(s, q): float(df[(df.side == s) & (df.horizon == f"q{q}")].p50.iloc[0]) for s in SIDES for q in QS}


def stats(old, new, j):
    """Medians before and after, and the paired per-draw differences, at column j."""
    d = new[:, j] - old[:, j]
    return dict(
        p50_before=float(np.median(old[:, j])),
        p50_after=float(np.median(new[:, j])),
        delta_p50=float(np.median(new[:, j]) - np.median(old[:, j])),
        paired_median=float(np.median(d)),
        paired_p05=float(np.percentile(d, 5)),
        paired_p95=float(np.percentile(d, 95)),
        paired_mean=float(d.mean()),
        share_draws_moved=float((np.abs(d) > 1e-9).mean()),
    )


def relabel(out):
    """Rewrite label / d_numbers / note of the step rows in an existing WATERFALL.csv from STEPS (numbers untouched)."""
    df = pd.read_csv(out, dtype=str, keep_default_na=False)
    for st, label, dn, _, note in STEPS:
        m = df.step == st
        df.loc[m, "label"], df.loc[m, "d_numbers"], df.loc[m, "note"] = label, dn, note
    df.to_csv(out, index=False)
    return df


def build_table(seeds, n, scratch, out):
    """Builds WATERFALL.csv from the saved evaluations; the table must close at every side and horizon."""
    V = {k: load(scratch, k, seeds, n) for k in NODES}
    link_of = {NODES[i + 1]: (NODES[i], NODES[i + 1]) for i in range(len(NODES) - 1)}
    used = set()
    rows = []
    ref0, ref1 = c9e2_ref(), grid_ref()
    s0 = {k: load(scratch, k, (1,), 1000) for k in (K(START), K(END), K(END, "grid"), K(PX1_SMOKE))}
    draws = f"seeds {seeds[0]}-{seeds[-1]} x {n:,}"
    for side in SIDES:
        for j, q in enumerate(QS):
            base = dict(side=side, q=f"q{q}")
            # start, its reproduction and the start's draw set
            rows.append(
                dict(
                    base,
                    step="0",
                    label="Start: canonical run p6-c9e2eca0895e (headline_table5, hold / none / M / TC)",
                    commits=START,
                    d_numbers="",
                    p50_after=ref0[(side, q)],
                    draws="seed 1 x 1,000",
                    kind="level",
                )
            )
            v = float(np.median(s0[K(START)][side][:, j]))
            rows.append(
                dict(
                    base,
                    step="0r",
                    label="Start reproduction: c9e2's code re-run by this script",
                    commits=START,
                    d_numbers="D-RS-GRID-41",
                    p50_before=ref0[(side, q)],
                    p50_after=v,
                    delta_p50=v - ref0[(side, q)],
                    draws="seed 1 x 1,000",
                    kind="residual",
                )
            )
            w = float(np.median(V[K(START)][side][:, j]))
            rows.append(
                dict(
                    base,
                    step="0d",
                    label="Start draw set: c9e2's code, seed 1 x 1,000 -> the grid's draw index",
                    commits=START,
                    d_numbers="D-RS-GRID-41",
                    p50_before=v,
                    p50_after=w,
                    delta_p50=w - v,
                    draws=f"seed 1 x 1,000 -> {draws}",
                    kind="draws",
                    note="not paired (different draw sets); the first 1,000 draws of seed 1 are in both",
                )
            )
            for st, label, dn, ends, note in STEPS:
                links = [link_of[_node(e)] for e in ends]
                used.update(lk[1] for lk in links)
                if not links:
                    rows.append(
                        dict(
                            base,
                            step=st,
                            label=label,
                            d_numbers=dn,
                            commits="",
                            delta_p50=0.0,
                            paired_median=0.0,
                            paired_p05=0.0,
                            paired_p95=0.0,
                            paired_mean=0.0,
                            share_draws_moved=0.0,
                            draws=draws,
                            kind="step",
                            note=note,
                        )
                    )
                    continue
                d = sum(V[b][side][:, j] - V[a][side][:, j] for a, b in links)
                dp50 = sum(float(np.median(V[b][side][:, j]) - np.median(V[a][side][:, j])) for a, b in links)
                one = stats(V[links[0][0]][side], V[links[-1][1]][side], j) if len(links) == 1 else {}
                rows.append(
                    dict(
                        base,
                        step=st,
                        label=label,
                        d_numbers=dn,
                        commits="; ".join(
                            f"{a[0][:8]}{'@' + ','.join(f'{k}={x}' for k, x in a[2]) if a[2] else ''}{'/grid' if a[1] == 'grid' else ''}"
                            f" -> {b[0][:8]}{'@' + ','.join(f'{k}={x}' for k, x in b[2]) if b[2] else ''}{'/grid' if b[1] == 'grid' else ''}"
                            for a, b in links
                        ),
                        p50_before=one.get("p50_before"),
                        p50_after=one.get("p50_after"),
                        delta_p50=dp50,
                        paired_median=float(np.median(d)),
                        paired_p05=float(np.percentile(d, 5)),
                        paired_p95=float(np.percentile(d, 95)),
                        paired_mean=float(d.mean()),
                        share_draws_moved=float((np.abs(d) > 1e-9).mean()),
                        draws=draws,
                        kind="step",
                        note=note,
                    )
                )
            end = float(np.median(V[K(END, "grid")][side][:, j]))
            tot = end - w
            steps = [r for r in rows if r["side"] == side and r["q"] == f"q{q}" and r["kind"] == "step"]
            rows.append(
                dict(
                    base,
                    step="R",
                    label="Residual: the change in the p50 over the steps less the sum of the steps' paired medians (medians do not add)",
                    d_numbers="D-RS-GRID-41",
                    delta_p50=0.0,
                    paired_median=tot - sum(r["paired_median"] for r in steps),
                    draws=draws,
                    kind="residual",
                    note=f"steps' delta_p50 sum to {sum(r['delta_p50'] for r in steps):.6f} against the total {tot:.6f} (telescoping); "
                    f"steps' paired medians sum to {sum(r['paired_median'] for r in steps):.6f}",
                )
            )
            rows.append(
                dict(
                    base,
                    step="Er",
                    label="End reproduction: the grid path re-run by this script vs GRID.csv",
                    commits=END,
                    d_numbers="D-RS-GRID-41",
                    p50_before=end,
                    p50_after=ref1[(side, q)],
                    delta_p50=ref1[(side, q)] - end,
                    draws=draws,
                    kind="residual",
                )
            )
            rows.append(
                dict(
                    base,
                    step="E",
                    label="End: frozen grid grid-20261205-90964eb6, match_s4281 + retal_tc (GRID.csv)",
                    commits=END,
                    d_numbers="",
                    p50_after=ref1[(side, q)],
                    draws=draws,
                    kind="level",
                )
            )
            rows.append(
                dict(
                    base,
                    step="T",
                    label="Total: end less start (= 0r + 0d + the steps' delta_p50 + Er)",
                    commits=f"{START} -> {END}",
                    p50_before=ref0[(side, q)],
                    p50_after=ref1[(side, q)],
                    delta_p50=ref1[(side, q)] - ref0[(side, q)],
                    draws="",
                    kind="total",
                )
            )
            # the smoke row: PX1's smoke against the frozen grid
            a, b, c = s0[K(PX1_SMOKE)][side], s0[K(END, "grid")][side], V[K(END, "grid")][side]
            x = stats(a, b, j)
            rows.append(
                dict(
                    base,
                    step="S1",
                    label="Smoke vs grid, code: PX1's smoke (3558a74b, pt_headline's config path) -> e4e38eff's grid path, same draws",
                    commits=f"{PX1_SMOKE} -> {END}/grid",
                    d_numbers="D-RS-PX1-05; then D-RS-INT-22/23/24, D-RS-FIX2-*, D-RS-PX1-08",
                    draws="seed 1 x 1,000",
                    kind="smoke",
                    **x,
                )
            )
            rows.append(
                dict(
                    base,
                    step="S2",
                    label="Smoke vs grid, draw set: e4e38eff's grid path, seed 1 x 1,000 -> seeds 1-5 x 2,000",
                    commits=END,
                    d_numbers="D-RS-GRID-41",
                    p50_before=x["p50_after"],
                    p50_after=float(np.median(c[:, j])),
                    delta_p50=float(np.median(c[:, j])) - x["p50_after"],
                    draws=f"seed 1 x 1,000 -> {draws}",
                    kind="smoke",
                    note="not paired (different draw sets)",
                )
            )
    missing = [k for k in NODES[1:] if k not in used]
    assert not missing, f"chain links not mapped to a step: {missing}"
    df = pd.DataFrame(rows)
    cols = [
        "side",
        "q",
        "step",
        "kind",
        "label",
        "d_numbers",
        "commits",
        "p50_before",
        "p50_after",
        "delta_p50",
        "paired_median",
        "paired_p05",
        "paired_p95",
        "paired_mean",
        "share_draws_moved",
        "draws",
        "note",
    ]
    df = df[cols]
    # the waterfall must close: start + 0r + 0d + steps + Er = end, at every side and q
    for (side, q), g in df.groupby(["side", "q"]):
        s = g[g.step == "0"].p50_after.iloc[0] + g[g.kind.isin(["residual", "draws", "step"]) & (g.step != "R")].delta_p50.sum()
        e = g[g.step == "E"].p50_after.iloc[0]
        assert abs(s - e) < 1e-9, f"waterfall does not close at {side} {q}: {s} vs {e}"
    df.to_csv(out, index=False, float_format="%.6g")
    show = df[(df.side == "relative")][["q", "step", "delta_p50", "paired_median", "paired_p05", "paired_p95"]]
    print(show.pivot_table(index="step", columns="q", values=["delta_p50", "paired_median"], sort=False).round(3).to_string())
    return df
