"""WATERFALL_CAND1207.csv: the headline (match_s4281 + retal_tc, delay_installed, grid path) from c1f7a5e0 to 8904cb49 by merged change,
on the grid's draw index (method D-RS-GRID-41, waterfall.py eval --path grid). Columns as validation/restructure/waterfall/WATERFALL.csv."""

from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from pipeline.paths import data_dir, worktrees_dir

W = data_dir() / "cand1207" / "waterfall"
GRID = worktrees_dir() / "fullcheck" / "grid" / "GRID.csv"  # candidate build grid-20261207-8904cb49 (commit 534c7328), read only
START, END, PREV = "c1f7a5e0", "8904cb49", "2d74d1ec"
QS = (16, 28)
SIDES = ("relative", "china", "west")
ALL = (1, 2, 3, 4, 5)
MID = tuple(int(x) for x in sys.argv[1]) if len(sys.argv) > 1 else ALL  # seeds of the intermediate steps

# steps: (step, label, D-numbers, the evaluated commits each link ends at, note)
STEPS = [
    ("1", "px2c: litho_cn.vintage 2021-24 totals at their inputs' precision", "D-RS-PX2C-01/01a/01b, D-NW0-4", ["d50d77b1"], ""),
    (
        "2",
        "crows + r202d: (c)-context row eligibility; R2-02d news basis (pipeline only)",
        "D-RS-CROWS-01..01h, D-RS-R2D-01..01h",
        ["a716ad5e", "c743ddd1"],
        "",
    ),
    ("3", "bu: bu calibration gap closed as resolved (flag stays off)", "D-RS-BU-01..01e", ["bac6b2db"], ""),
    ("4", "stock0: stock0_share re-derivation (Branch 2)", "D-RS-S0-01..02f", ["39342a85"], ""),
    ("5", "bugfix: note 206 bug fixes", "D-RS-BF-01..01d", ["0309d4f0"], ""),
    (
        "6",
        "f1rebase: F1 non-fab re-base (with the INT-30 snapshot commits before it)",
        "D-RS-F1R-01..01c, D-RS-INT-30",
        ["08122d65"],
        "the link spans de26b1fe / f4af7cc2 (snapshots only)",
    ),
    (
        "7",
        "convout: conv.output_mh100e_q high 0.5 -> 0.66 (widen-only), then INT-34's params file regeneration",
        "D-RS-CONVOUT-02c/02d/02e, D-RS-INT-31..34, D-RS-P215-01..01f",
        ["1e6e412f", "62bf5547"],
        "the first link spans INT-31/32 (snapshots, tests) and parts215 (context evidence)",
    ),
    ("8", "fadereach: note 212 fade reach (strict per-row tier map)", "D-RS-FADE-06..06n", ["ef917801"], ""),
    (
        "9",
        "evidence-ingest lanes (pipeline only): qcfix, tx1206, stgingest, P215-02, intfix, theinfo, papers2, xlscheck",
        "D-RS-QC-01/01a, D-RS-TX-01..01i, D-RS-STG-01..02g, D-RS-P215-02, D-RS-INTFIX-01, D-RS-TI-01..01e, D-RS-PAP2-01..01d, D-RS-XLS-01..01e",
        ["e891d2e9", "8a05c8b3", "9b26e530", "3e3b9d68", "12a5b08a", "e4667032"],
        "",
    ),
    ("10", "ussite: m_cts 0.64 computed, increment clock, library responses", "D-RS-USS-02/02a/02b", ["ed86d7de"], ""),
    (
        "11",
        "rrtriage-noE: WF6 0.05|0.1|0.9 computed and the triage rows (without the E undo), with INT-35's snapshot re-take",
        "D-RS-RRTRIAGE-01..08, D-HC-42, D-RS-INT-35, D-RS-USS-01b",
        ["78f7f810"],
        "the link spans e642320d / 745f9fef (snapshots)",
    ),
    ("12", "verifypass: basis gate (with INT-36's snapshot re-take)", "D-RS-VER-02..06a, D-RS-INT-36", ["56bfa185"], ""),
    ("13", "payloads: browser captures imported", "D-RS-PAY-01..05a", ["37391d0b"], ""),
    ("14", "gradeof: grade_of / parameters_table / rule_eligibility", "D-RS-GRD-01..02c, D-RS-FADE-07d", ["046b0d13"], ""),
    ("15", "hygiene: LF writers, conflict-marker tests", "D-RS-HYG-01..03b", ["1e1b84e3"], ""),
    (
        "16",
        "redfix: regressions R1-R3 fixed (cal_reach keys; west_core.sales re-pointed; chain7_phase6 fleet_wear shared), stale pins",
        "D-RS-RED-01..16, 10a, 15a",
        ["8904cb49"],
        "",
    ),
]
CHAIN = [START] + [c for s in STEPS for c in s[3]]


def load(c, seeds):
    """A commit's grid-path delay series per side, seeds concatenated."""
    d = np.load(W / "npz" / f"{c}_grid_n2000_s{''.join(map(str, seeds))}.npz")
    return {side: np.concatenate([d[f"{side}_s{s}"] for s in seeds]) for side in SIDES}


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


def grid_ref():
    """The candidate grid's headline p50 per side and horizon."""
    df = pd.read_csv(GRID, usecols=["combo", "side", "axis", "line", "horizon", "p50", "run_id"])
    df = df[(df.combo == "match_s4281+retal_tc") & (df.axis == "months") & (df.line == "delay_installed")]
    assert set(df.run_id) == {"grid-20261207-8904cb49"}, set(df.run_id)
    return {(s, q): float(df[(df.side == s) & (df.horizon == f"q{q}")].p50.iloc[0]) for s in SIDES for q in QS}


def main():
    """Builds WATERFALL_CAND1207.csv."""
    mid = f"seeds {MID[0]}-{MID[-1]} x 2,000" if len(MID) > 1 else f"seed {MID[0]} x 2,000"
    alls = "seeds 1-5 x 2,000"
    V = {c: load(c, MID) for c in CHAIN}
    E = {c: load(c, ALL) for c in (START, END, PREV)}
    ref = grid_ref()
    rows = []
    for side in SIDES:
        for j, q in enumerate(QS):
            base = dict(side=side, q=f"q{q}")
            rows.append(
                dict(
                    base,
                    step="0",
                    kind="level",
                    label="Start: c1f7a5e0 (Merge restructure/fadeev), grid path",
                    commits=START,
                    p50_after=float(np.median(E[START][side][:, j])),
                    draws=alls,
                )
            )
            for st, label, dn, ends, note in STEPS:
                links = [(CHAIN[CHAIN.index(e) - 1], e) for e in ends]
                d = sum(V[b][side][:, j] - V[a][side][:, j] for a, b in links)
                dp50 = sum(float(np.median(V[b][side][:, j]) - np.median(V[a][side][:, j])) for a, b in links)
                rows.append(
                    dict(
                        base,
                        step=st,
                        kind="step",
                        label=label,
                        d_numbers=dn,
                        commits="; ".join(f"{a} -> {b}" for a, b in links),
                        p50_before=float(np.median(V[links[0][0]][side][:, j])),
                        p50_after=float(np.median(V[links[-1][1]][side][:, j])),
                        delta_p50=dp50,
                        paired_median=float(np.median(d)),
                        paired_p05=float(np.percentile(d, 5)),
                        paired_p95=float(np.percentile(d, 95)),
                        paired_mean=float(d.mean()),
                        share_draws_moved=float((np.abs(d) > 1e-9).mean()),
                        draws=mid,
                        note=note,
                    )
                )
            steps = [r for r in rows if r["side"] == side and r["q"] == f"q{q}" and r["kind"] == "step"]
            tot_mid = float(np.median(V[END][side][:, j]) - np.median(V[START][side][:, j]))
            rows.append(
                dict(
                    base,
                    step="R",
                    kind="residual",
                    d_numbers="D-RS-GRID-41",
                    label="Residual: the change in the p50 over the steps less the sum of the steps' paired medians (medians do not add)",
                    delta_p50=0.0,
                    paired_median=tot_mid - sum(r["paired_median"] for r in steps),
                    draws=mid,
                    note=f"steps' delta_p50 sum to {sum(r['delta_p50'] for r in steps):.6f} against the total {tot_mid:.6f} (telescoping); "
                    f"steps' paired medians sum to {sum(r['paired_median'] for r in steps):.6f}",
                )
            )
            end = float(np.median(E[END][side][:, j]))
            rows.append(
                dict(
                    base,
                    step="Er",
                    kind="residual",
                    label="End reproduction: 8904cb49's grid path re-run by this script vs the candidate GRID.csv",
                    commits=END,
                    d_numbers="D-RS-GRID-41",
                    p50_before=end,
                    p50_after=ref[(side, q)],
                    delta_p50=ref[(side, q)] - end,
                    draws=alls,
                    note="GRID.csv of grid-20261207-8904cb49 (fullcheck worktree, commit 534c7328)",
                )
            )
            rows.append(
                dict(
                    base,
                    step="E",
                    kind="level",
                    label="End: candidate grid grid-20261207-8904cb49, match_s4281 + retal_tc (GRID.csv)",
                    commits=END,
                    p50_after=ref[(side, q)],
                    draws=alls,
                )
            )
            x = stats(E[START][side], E[END][side], j)
            rows.append(
                dict(
                    base,
                    step="T",
                    kind="total",
                    label="Total: end against start, paired on the same draws (c1f7a5e0 -> 8904cb49)",
                    commits=f"{START} -> {END}",
                    d_numbers="",
                    draws=alls,
                    **x,
                )
            )
            x = stats(E[PREV][side], E[END][side], j)
            rows.append(
                dict(
                    base,
                    step="X",
                    kind="total",
                    label="End against the earlier candidate's base 2d74d1ec, paired on the same draws",
                    commits=f"{PREV} -> {END}",
                    draws=alls,
                    **x,
                )
            )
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
    df = df.reindex(columns=cols)
    df.to_csv(W / "WATERFALL_CAND1207.csv", index=False, float_format="%.6g")
    show = df[df.side == "relative"][["q", "step", "delta_p50", "paired_median", "paired_p05", "paired_p95", "share_draws_moved"]]
    pd.set_option("display.width", 200)
    print(show.to_string(index=False))
    for side in SIDES:
        for q in QS:
            r = df[(df.side == side) & (df.q == f"q{q}") & (df.step == "Er")].iloc[0]
            print(f"Er {side} q{q}: script {r.p50_before!r} GRID {r.p50_after!r} diff {r.delta_p50:.3g}")


if __name__ == "__main__":
    main()
