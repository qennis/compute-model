"""PILZ merge packs lane: which PILZ change moved the China numbers (the NUMBERS_DIFF 'reason' column).

On the article's reference path (ndaa_fy27_final, static China, grid.build.setup / batch_P / bseries._china, as
validation/restructure/artfig2/src/a2_a4_a7.py), the same draws are run under the PILZ flags' rules before (pipeline.runs.pins.
PILZ_BEFORE) and then with the merged defaults switched on one at a time, cumulatively:
  S0 before (stock_def fu at T2k, smuggled on fab output with the share response, no HK H200 landing, no US-site migration)
  S1 + smuggling world (smuggled_anchor world, smuggled_response replace; D-PILZ-MERGE-SMUGGLING-01, -03)
  S2 + H200 in Hong Kong (licensed_hk_stock land; D-PILZ-MERGE-H200-05)
  S3 + remote-access migration m (rented_us_migration share; D-PILZ-MERGE-REMOTE-01)
  S4 + all chips headline (stock_def all; D-PILZ-MERGE-ALLCOMPUTE-01) = the merged default
The US mirror (D-PILZ-MERGE-MIRROR-01) multiplies the US stock by 1 under stock_def all: it moves no headline number; under the
frontier-usable sensitivity it is the US large-cluster share (validation/pilz/merge_mirror).
Each step's contribution: per-draw paired difference of consecutive states (median and 5th-95th); levels as p05/p50/p95 in the
run's own installed units (bseries._level, not the export's M H100e), so level steps are read as ratios (step_rel_*), delays in months.
Usage (repo root): PYTHONPATH=$PWD OMP_NUM_THREADS=1 python -W ignore attribution.py --out DIR [--n 2000] [--seeds 1]"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import time
from pathlib import Path

os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

PKG = "ndaa_fy27_final"
YEARS = {"2026": 0, "2027": 4, "2028": 8, "2030": 16}
STATES = [
    ("S0_before", "rules before the PILZ merge", {}),
    ("S1_smuggling_world", "smuggling world", {"smuggled_anchor": None, "smuggled_response": None}),
    ("S2_h200_hk", "H200 HK", {"licensed_hk_stock": None}),
    ("S3_remote_m", "remote m", {"rented_us_migration": None}),
    ("S4_all_chips", "all-chips headline", {"stock_def": None, "fu_threshold": None}),
]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--seeds", default="1")
    a = ap.parse_args(argv)
    from grid import build as gb
    from model import bseries
    from pipeline.restructure import policy_run as pr
    from pipeline.runs.pins import PILZ_BEFORE
    from model.phase2 import lag_basis

    t0 = time.time()
    cfg0, table, grid, lib = gb.setup()
    pr.set_cut_high(table)
    qs = grid.quarter_steps
    mi = gb._mi(lib, PKG)
    new = {k: cfg0["model"][k] for k in PILZ_BEFORE}
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    recs = {}
    for seed in [int(s) for s in a.seeds.split(",")]:
        P = gb.batch_P(table, cfg0, seed, a.n)
        flags = dict(PILZ_BEFORE)
        for sid, lab, flip in STATES:
            for k in flip:
                flags[k] = new[k]
            cfg = dict(cfg0, model=dict(cfg0["model"], **mi.cfg_model, **flags))
            Pd = bseries.derived(P, cfg)
            base = bseries._china(Pd, cfg, grid, None, None)
            run = bseries._china(Pd, cfg, grid, dict(mi.c_A), base)
            zb, zr = bseries._level(base, "installed")[:, qs], bseries._level(run, "installed")[:, qs]
            d = 3 * bseries.lag(zr, zb, lag_basis(cfg))[0]
            r = recs.setdefault(sid, {})
            for y, j in YEARS.items():
                r.setdefault(f"china_installed_nnc_{y}", []).append(zb[:, j])
                r.setdefault(f"china_installed_ndaa_{y}", []).append(zr[:, j])
                if y in ("2028", "2030"):
                    r.setdefault(f"delay_ndaa_{y}", []).append(d[:, j])
            r["flags"] = json.dumps(flags, sort_keys=True)
            print(seed, sid, f"{time.time() - t0:.0f}s", flush=True)
    rows = []
    prev = None
    for sid, lab, _ in STATES:
        r = recs[sid]
        for k, v in r.items():
            if k == "flags":
                continue
            x = np.concatenate(v)
            p = np.nanpercentile(x, [5, 50, 95])
            row = dict(state=sid, label=lab, quantity=k, p05=p[0], p50=p[1], p95=p[2], n_draws=len(x))
            if prev is not None:
                dx = x - np.concatenate(recs[prev][k])
                q = np.nanpercentile(dx, [5, 50, 95])
                row.update(step_p05=q[0], step_p50=q[1], step_p95=q[2])
                if not k.startswith("delay"):  # levels: the run's own units, so the step is also given as a per-draw ratio - 1
                    with np.errstate(divide="ignore", invalid="ignore"):
                        rr = x / np.concatenate(recs[prev][k]) - 1
                    q = np.nanpercentile(rr, [5, 50, 95])
                    row.update(step_rel_p05=q[0], step_rel_p50=q[1], step_rel_p95=q[2])
            rows.append(row)
        prev = sid
    pd.DataFrame(rows).to_csv(out / "ATTRIBUTION.csv", index=False)
    head = subprocess.run(["git", "rev-parse", "--short=8", "HEAD"], capture_output=True, text=True).stdout.strip()
    meta = dict(git_head=head, n=a.n, seeds=a.seeds, package=PKG, before=PILZ_BEFORE, new=new,
                states={s: recs[s]["flags"] for s, _, _ in STATES}, seconds=round(time.time() - t0))
    (out / "ATTRIBUTION_META.json").write_text(json.dumps(meta, indent=1))
    print("done", meta["seconds"])


if __name__ == "__main__":
    main()
