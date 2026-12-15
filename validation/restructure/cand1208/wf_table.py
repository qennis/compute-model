"""WATERFALL_CAND1207R.csv and NAMED_STATES.csv for the re-freeze grid-20261207r-f247787f (commit 7ef449f1), from the
wf_eval.py arrays in ~/match_data/scratch_wfall/npz (grid path, seeds 1-5 x 2,000, the same draw index at every commit: paired).

Waterfall steps (first-parent commits of restructure/integration):
  S0 42e3ce37  registered cand1207 canonical (grid-20261207-8904cb49 outputs 534c7328 + two docs/test commits; model inputs = 8904cb49)
  S1 3659a55d  + 0b (the E undo, D-RS-EUNDO-01: six west_core.sales rows); spans the merges before it, which the earlier waterfall
               found move no headline cell
  S2 62ce67a8  + 0a (model.fade_form reach)
  S3 f247787f  + the correctness fixes merged for this build (D-RS-INT-38, D-RS-INT-39 and others) = the build's integration
Checks: S0 against the cand1207 GRID.csv (534c7328), S3 against this build's GRID.csv (7ef449f1), p05 / p50 / p95."""

from __future__ import annotations

import io
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

from pipeline.paths import data_dir

S = data_dir() / "scratch_wfall" / "npz"
HERE = Path(__file__).resolve().parent
NEW_GRID = HERE.parents[2] / "grid" / "GRID.csv"
QS = (8, 16, 28)
SIDES = ("relative", "china", "west")
SEEDS = (1, 2, 3, 4, 5)
H = "match_s4281+retal_tc"
STEPS = [
    ("S0", "42e3ce37", "42e3ce37.npz", "registered cand1207 canonical (grid-20261207-8904cb49; model inputs = 8904cb49)"),
    ("S1", "3659a55d", "3659a55d.npz", "+ 0b: restructure/eundo, E undo (six west_core.sales rows), D-RS-INT-37 batch 2"),
    ("S2", "62ce67a8", "62ce67a8.npz", "+ 0a: restructure/fadeswitch, model.fade_form reach (D-RS-FADE-07), D-RS-INT-37 batch 2"),
    (
        "S3",
        "f247787f",
        "f247787f_states.npz",
        "+ correctness lanes (papers2b, storefix, vrmerge, pinfix, floortrace, requote, testfix) = f247787f, the re-freeze's integration",
    ),
]
EARLIER = {("relative", 16): (7.7271, 7.73566, 7.6512), ("relative", 28): (18.2982, 18.3358, 18.5532)}  # waterfall_0b0a_20261207.csv S0/S1/S2


def load(f, state="headline"):
    """Per-side installed delays of one state, pooled over the seeds."""
    d = np.load(S / f)
    return {side: np.concatenate([d[f"{state}|{side}_s{s}"] for s in SEEDS]) for side in SIDES}


def grid_cells(text_or_path, combo=H):
    """The months / delay_installed diff cells of one combo in a GRID.csv."""
    g = pd.read_csv(text_or_path, low_memory=False)
    g = g[
        (g.combo == combo)
        & (g.axis == "months")
        & (g.line == "delay_installed")
        & (g.level == "diff")
        & g.country.isna()
        & g.sector.isna()
        & g.firm.isna()
        & g.horizon.isin([f"q{q}" for q in QS])
    ]
    return {(r.side, int(r.horizon[1:])): (r.p05, r.p50, r.p95, r.status, r.run_id) for r in g.itertuples()}


def q(v, p):
    """The p-th percentile of v."""
    return float(np.percentile(v, p))


def main():
    """Build WATERFALL_CAND1207R.csv and NAMED_STATES.csv."""
    V = {st: load(f) for st, _, f, _ in STEPS}
    old = grid_cells(
        io.StringIO(subprocess.run(["git", "-C", str(HERE.parents[2]), "show", "534c7328:grid/GRID.csv"], capture_output=True, text=True, check=True).stdout)
    )
    new = grid_cells(NEW_GRID)
    rows = []
    for side in SIDES:
        for j, qq in enumerate(QS):
            base = dict(side=side, q=f"q{qq}", cell=f"{H} (realloc_none), months, delay_installed, diff", seeds="1-5", draws_per_seed=2000)
            for st, c, _, lab in STEPS:
                v = V[st][side][:, j]
                rows.append(dict(base, kind="level", step=st, commit=c, label=lab, p05=q(v, 5), p50=q(v, 50), p95=q(v, 95), mean=float(v.mean())))
            for a, b, lab in (
                ("S0", "S1", "0b: E undo (S1 - S0)"),
                ("S1", "S2", "0a after 0b: fade reach (S2 - S1)"),
                ("S2", "S3", "correctness lanes (S3 - S2)"),
                ("S0", "S3", "total (S3 - S0)"),
            ):
                x, y = V[a][side][:, j], V[b][side][:, j]
                d = y - x
                rows.append(
                    dict(
                        base,
                        kind="step",
                        step=f"{b}-{a}",
                        commit=f"{dict((s, c) for s, c, _, _ in STEPS)[a]} -> {dict((s, c) for s, c, _, _ in STEPS)[b]}",
                        label=lab,
                        p05=q(d, 5),
                        p50=q(d, 50),
                        p95=q(d, 95),
                        mean=float(d.mean()),
                        shift_in_medians=q(y, 50) - q(x, 50),
                        share_draws_changed=float((np.abs(d) > 1e-9).mean()),
                        max_abs_paired=float(np.abs(d).max()),
                    )
                )
            # checks
            for st, ref, name in (
                ("S0", old, "S0 vs cand1207 GRID.csv (534c7328, grid-20261207-8904cb49)"),
                ("S3", new, "S3 vs re-freeze GRID.csv (7ef449f1, grid-20261207r-f247787f)"),
            ):
                v = V[st][side][:, j]
                r = ref[(side, qq)]
                diffs = [q(v, 5) - r[0], q(v, 50) - r[1], q(v, 95) - r[2]]
                rows.append(
                    dict(
                        base,
                        kind="check",
                        step=st,
                        commit=r[4],
                        label=name,
                        p05=r[0],
                        p50=r[1],
                        p95=r[2],
                        max_abs_diff_vs_grid=float(max(abs(x) for x in diffs)),
                        check="pass" if max(abs(x) for x in diffs) <= 1e-12 else "FAIL",
                    )
                )
            if (side, qq) in EARLIER:
                for k, st in enumerate(("S0", "S1", "S2")):
                    p = q(V[st][side][:, j], 50)
                    rows.append(
                        dict(
                            base,
                            kind="check",
                            step=st,
                            label=f"{st} p50 vs the earlier waterfall_0b0a_20261207.csv (6 s.f.)",
                            p50=EARLIER[(side, qq)][k],
                            max_abs_diff_vs_grid=abs(p - EARLIER[(side, qq)][k]),
                            check="pass" if abs(p - EARLIER[(side, qq)][k]) <= 1e-4 else "FAIL",
                        )
                    )
    df = pd.DataFrame(rows)
    s32 = df[(df.kind == "step") & (df.step == "S3-S2")]
    lanes = (
        "S3 - S2 max |paired delta| over every cell and draw = %.3g: papers2b / INT-39 / requote (pipeline, evidence), storefix, vrmerge "
        "(no model inputs), pinfix (configs/phase8b_changes.yaml list only), testfix (output-only keys in model/china.py) and floortrace "
        "fix (1) (D-RS-FLT-03: acts only when model.litho_uptime_floor == record; the headline has it off, configs/toy.yaml) "
        "move no headline cell" % s32.max_abs_paired.max()
    )
    df["note"] = ""
    df.loc[(df.kind == "step") & (df.step == "S3-S2"), "note"] = lanes
    df["grid"] = "grid-20261207r-f247787f (outputs 7ef449f1)"
    cols = [
        "side",
        "q",
        "kind",
        "step",
        "commit",
        "label",
        "p05",
        "p50",
        "p95",
        "mean",
        "shift_in_medians",
        "share_draws_changed",
        "max_abs_paired",
        "max_abs_diff_vs_grid",
        "check",
        "cell",
        "seeds",
        "draws_per_seed",
        "grid",
        "note",
    ]
    df.reindex(columns=cols).to_csv(HERE / "WATERFALL_CAND1207R.csv", index=False, float_format="%.9g")
    pd.set_option("display.width", 220)
    print(df[(df.side == "relative") & (df.kind == "level")][["q", "step", "p05", "p50", "p95"]].to_string(index=False))
    print(df[(df.side == "relative") & (df.kind == "step")][["q", "step", "p05", "p50", "p95", "shift_in_medians", "max_abs_paired"]].to_string(index=False))
    ch = df[df.kind == "check"]
    print(ch.groupby(["label", "check"]).max_abs_diff_vs_grid.max().to_string())
    print(lanes)
    named(new)


# --- NAMED_STATES.csv -------------------------------------------------------------------------------------------------------------

NAMED = [  # (family, state, combo, run-key or None (read from GRID), library status, what)
    (
        "fade",
        "coupling-O (golden-tool re-anchoring lost)",
        "match_s4281+retal_tc+fade_reach_coupling_O+realloc_none",
        "coupling_O",
        "stub",
        "reach fade, F all / O none, coupling loop on O",
    ),
    ("fade", "both none", "match_s4281+retal_tc+fade_reach_none+realloc_none", "both_none", "stub", "reach fade, tiers F and O none, coupling on F"),
    ("fade", "both all", "match_s4281+retal_tc+fade_reach_all+realloc_none", "both_all", "stub", "reach fade, tiers F and O all, coupling on F"),
    (
        "fade",
        "parts_dry",
        "match_s4281+retal_tc+parts_dry+realloc_none",
        "parts_dry",
        "stub",
        "parts supply dry (cover at stock.cover_months low, no leakage) at the reach headline tiers",
    ),
    (
        "us_site_migration",
        "m = 0 (zero)",
        "match_s4281+retal_tc+realloc_none+us_site_migration_zero",
        "usm_zero",
        "stub",
        "US-site migration, m = 0 (bit for bit the default by its entry)",
    ),
    ("us_site_migration", "m = 0.25 (quarter)", "match_s4281+retal_tc+realloc_none+us_site_migration", None, "example", "US-site migration, m = 0.25"),
    ("us_site_migration", "m = 0.5 (half)", "match_s4281+retal_tc+realloc_none+us_site_migration_half", None, "example", "US-site migration, m = 0.5"),
    (
        "us_site_migration",
        "m = 0.64 (CTS-implied)",
        "match_s4281+retal_tc+realloc_none+us_site_migration_cts",
        None,
        "example",
        "US-site migration, m = 0.64 (CTS's one-fifth net cut at rule_reach 0.55)",
    ),
]


def named(new):
    """Rows of NAMED_STATES.csv: each named state against the grid's cells."""
    g = NEW_GRID
    hd = load("f247787f_states.npz")
    chk = load("f247787f_states.npz", "usm_quarter_check")
    rows = []
    hgrid = grid_cells(g, "match_s4281+retal_tc+realloc_none")
    for fam, state, combo, key, lst, what in [
        ("headline", "(headline) realloc_none", "match_s4281+retal_tc+realloc_none", None, "example", "the headline pair, fade_form reach")
    ] + NAMED:
        gc = grid_cells(g, combo)
        run = load("f247787f_states.npz", key) if key else None
        for side in SIDES:
            for j, qq in enumerate(QS):
                r = dict(
                    family=fam,
                    state=state,
                    combo=combo,
                    side=side,
                    q=f"q{qq}",
                    library_status=lst,
                    what=what,
                    never_blend="named state: shown beside the headline, never blended into it",
                )
                hp50 = hgrid[(side, qq)][1]
                if run is not None:
                    v, h = run[side][:, j], hd[side][:, j]
                    d = v - h
                    r.update(
                        source="run (lane WFALL, wf_eval.py at f247787f, grid path, seeds 1-5 x 2,000; not in GRID: "
                        + (gc[(side, qq)][3] if (side, qq) in gc else "absent")
                        + ")",
                        p05=q(v, 5),
                        p50=q(v, 50),
                        p95=q(v, 95),
                        shift_in_medians_vs_headline=q(v, 50) - hp50,
                        paired_delta_p50=q(d, 50),
                        paired_delta_p05=q(d, 5),
                        paired_delta_p95=q(d, 95),
                        paired_share_up=float((d > 1e-9).mean()),
                        paired_share_down=float((d < -1e-9).mean()),
                    )
                else:
                    c = gc[(side, qq)]
                    r.update(source=f"GRID.csv ({c[4]}, status {c[3]})", p05=c[0], p50=c[1], p95=c[2], shift_in_medians_vs_headline=c[1] - hp50)
                    if combo.endswith("+us_site_migration"):
                        v, h = chk[side][:, j], hd[side][:, j]
                        d = v - h
                        diff = max(abs(q(v, 5) - c[0]), abs(q(v, 50) - c[1]), abs(q(v, 95) - c[2]))
                        r.update(
                            paired_delta_p50=q(d, 50),
                            paired_delta_p05=q(d, 5),
                            paired_delta_p95=q(d, 95),
                            paired_share_up=float((d > 1e-9).mean()),
                            paired_share_down=float((d < -1e-9).mean()),
                            check=f"evaluator re-run of this GRID cell: max |p05/p50/p95 diff| {diff:.3g}",
                        )
                if fam == "headline":
                    v = hd[side][:, j]
                    diff = max(abs(q(v, 5) - r["p05"]), abs(q(v, 50) - r["p50"]), abs(q(v, 95) - r["p95"]))
                    r["check"] = f"evaluator headline vs this GRID cell: max |p05/p50/p95 diff| {diff:.3g}"
                if key == "usm_zero":
                    r["check"] = f"max |zero - headline| per draw {float(np.abs(run[side][:, j] - hd[side][:, j]).max()):.3g}"
                rows.append(r)
    df = pd.DataFrame(rows)
    df["grid_run"] = "grid-20261207r-f247787f (outputs 7ef449f1)"
    cols = [
        "family",
        "state",
        "combo",
        "side",
        "q",
        "p05",
        "p50",
        "p95",
        "shift_in_medians_vs_headline",
        "paired_delta_p50",
        "paired_delta_p05",
        "paired_delta_p95",
        "paired_share_up",
        "paired_share_down",
        "source",
        "library_status",
        "what",
        "check",
        "never_blend",
        "grid_run",
    ]
    df.reindex(columns=cols).to_csv(HERE / "NAMED_STATES.csv", index=False, float_format="%.9g")
    print(
        df[(df.side == "relative") & (df.q == "q16")][["state", "p50", "p05", "p95", "shift_in_medians_vs_headline", "paired_delta_p50", "check"]].to_string(
            index=False
        )
    )


if __name__ == "__main__":
    main()
