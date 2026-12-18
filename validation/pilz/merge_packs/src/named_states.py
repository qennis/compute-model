"""results/named_states.csv for the CTS comparison (build_comparison.py rows F1, F2, R1) on a new build: the named states read beside
the headline, run on the grid's own draws with the grid's own code path, so the headline row reproduces the GRID.csv cell exactly.

The 8 Dec file (release tree results/named_states.csv, grid-20261208-f247787f) has no producer in the repo (merge_cts/HOWTO
section 2, open item); this writes the same columns for the states build_comparison.py reads, plus their siblings:
  headline          (headline) realloc_none           match_s4281+retal_tc+realloc_none (the GRID.csv cell: the check)
  fade              both all, both none, coupling-O, parts_dry   (+ fade_reach_all | fade_reach_none | fade_reach_coupling_O | parts_dry)
  us_site_migration m = 0 (zero), m = 0.25 (quarter), m = 0.5 (half), m = 0.64 (CTS-implied)
                    (+ us_site_migration_zero | us_site_migration | us_site_migration_half | us_site_migration_cts)
Each state is grid.build.plan's core_combo (library.combine of its example responses; a stub response's model flags are its
configs/toy.yaml variant of the same name) run through
bseries.series exactly as grid.build.core_job does (one pair per run, seeds 1-5 x 2,000 = the grid's draws); delay_china_installed,
delay_west_installed and relative_installed at q8 / q16 / q28 (quarters after each draw's cut). Paired columns: the per-draw
difference state minus headline.
Usage (repo root): PYTHONPATH=$PWD python named_states.py OUT_CSV GRID_CSV [--n 2000] [--seeds 1,2,3,4,5]"""

from __future__ import annotations

import argparse
import os
import time
from pathlib import Path

os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

POLICY, RETAL = "match_s4281", "retal_tc"
STATES = [
    ("headline", "(headline) realloc_none", ["realloc_none"]),
    ("fade", "both all", ["fade_reach_all", "realloc_none"]),
    ("fade", "both none", ["fade_reach_none", "realloc_none"]),
    ("fade", "coupling-O (golden-tool re-anchoring lost)", ["fade_reach_coupling_O", "realloc_none"]),
    ("fade", "parts_dry", ["parts_dry", "realloc_none"]),
    ("us_site_migration", "m = 0 (zero)", ["us_site_migration_zero", "realloc_none"]),
    ("us_site_migration", "m = 0.25 (quarter)", ["us_site_migration", "realloc_none"]),
    ("us_site_migration", "m = 0.5 (half)", ["us_site_migration_half", "realloc_none"]),
    ("us_site_migration", "m = 0.64 (CTS-implied)", ["us_site_migration_cts", "realloc_none"]),
]
SIDES = {"china": "delay_china_installed", "west": "delay_west_installed", "relative": "relative_installed"}
QH = (8, 16, 28)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("grid_csv")
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--seeds", default="1,2,3,4,5")
    a = ap.parse_args(argv)
    from grid import build as gb
    from model import bseries
    from pipeline.restructure import policy_run as pr
    from pipeline.validation.a3_responses import combine

    t0 = time.time()
    cfg0, table, grid, lib = gb.setup()
    pr.set_cut_high(table)
    mi = gb._mi(lib, POLICY)
    Z = dict(gb._mi(lib, RETAL).c_Z)
    seeds = [int(s) for s in a.seeds.split(",")]
    run_id = pd.read_json(Path(a.grid_csv).parent / "GRID_MANIFEST.json", typ="series")["run_id"]
    vals: dict = {}
    for fam, state, resp in STATES:
        # stub responses (fade_reach_*, parts_dry, us_site_migration_zero) do not pass the library guard: their model flags are the
        # configs/toy.yaml variant of the same name (they change no allied text), applied on top of the example responses' combine
        lib_resp = [x for x in resp if x not in cfg0["variants"] or x == "realloc_none"]
        var = {k: v for x in resp if x in cfg0["variants"] and x != "realloc_none" for k, v in cfg0["variants"][x].items()}
        c_A, fl = combine(lib, dict(mi.c_A), lib_resp) if lib_resp else (dict(mi.c_A), {})
        fl = {**fl, **var}
        scen = "+".join([POLICY, *resp])
        cfg = dict(cfg0, model=dict(cfg0["model"], **mi.cfg_model, **fl),
                   phase2={"headline": scen, "allied": {scen: c_A}, "retaliation": {"R0": {}, RETAL: Z}, "report": {"grid": [[scen, RETAL]]}})
        for seed in seeds:
            P = gb.batch_P(table, cfg0, seed, a.n)
            ser, _ = bseries.series(P, cfg, grid, [(scen, RETAL)])
            s = ser[(scen, RETAL)]
            for side, k in SIDES.items():
                for h in QH:
                    vals.setdefault((state, side, h), []).append(np.asarray(s[k][:, h], float))
        print(state, f"{time.time() - t0:.0f}s", flush=True)
    rows = []
    for fam, state, resp in STATES:
        combo = "+".join([POLICY, RETAL, *resp])
        for side in SIDES:
            for h in QH:
                x = np.nan_to_num(np.concatenate(vals[(state, side, h)]), nan=0.0)
                hb = np.nan_to_num(np.concatenate(vals[("(headline) realloc_none", side, h)]), nan=0.0)
                p = np.percentile(x, [5, 50, 95])
                r = dict(family=fam, state=state, combo=combo, side=side, q=f"q{h}", p05=p[0], p50=p[1], p95=p[2],
                         shift_in_medians_vs_headline=p[1] - np.percentile(hb, 50))
                if fam != "headline":
                    d = x - hb
                    q = np.percentile(d, [5, 50, 95])
                    r.update(paired_delta_p50=q[1], paired_delta_p05=q[0], paired_delta_p95=q[2], paired_share_up=float((d > 1e-9).mean()),
                             paired_share_down=float((d < -1e-9).mean()))
                r.update(source=f"named_states.py on the grid's draws (seeds {a.seeds} x {a.n}), {run_id}", library_status="example",
                         what=state, never_blend="named state: shown beside the headline, never blended into it", grid_run=run_id)
                rows.append(r)
    df = pd.DataFrame(rows)
    # the check: the headline equals the GRID.csv cell (same draws, same code path)
    g = pd.read_csv(a.grid_csv, low_memory=False)
    hc = "+".join([POLICY, RETAL, "realloc_none"])
    checks = []
    for i, r in df[df.family == "headline"].iterrows():
        cell = g[(g.combo == hc) & (g.side == r.side) & (g.axis == "months") & (g.horizon == r.q) & (g.level == "diff")
                 & (g.line == "delay_installed")]
        d = float(np.max(np.abs(cell[["p05", "p50", "p95"]].astype(float).values[0] - r[["p05", "p50", "p95"]].astype(float).values))) if len(cell) else np.nan
        checks.append(d)
        df.loc[i, "check"] = f"vs GRID.csv {hc} {r.side} {r.q}: max |p05/p50/p95 diff| {d:.3g}"
    df.to_csv(a.out, index=False)
    print("done", f"{time.time() - t0:.0f}s", "headline vs GRID max diff", max(checks) if checks else None)


if __name__ == "__main__":
    main()
