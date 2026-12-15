"""A23 over time: the FY27 NDAA package's China delay with and without the allied-origin levers (NL / JP / KR / SG), no
reallocation, per run and per calendar quarter end (end-2026 .. end-2030). The states and the delay are a23_a27_states.py's (same
state_inputs, same usonly override, same China-only delay as bseries.series' delay_china_installed); this script only keeps every
quarter instead of end-2030. Its end-2030 column is checked against a23_a27_states.end2030 on seed 1.

Usage (repo root at the model build): PYTHONPATH=$PWD OMP_NUM_THREADS=1 python -W ignore a23_series.py --build B --out DIR [--n 2000]
Writes DIR/A23T_series.csv (per quarter end: quantiles of pkg, usonly, and usonly - pkg, months) and DIR/A23T_meta.json.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import a23_a27_states as A  # noqa: E402

LABELS = ["end-2026"] + [f"end-{y}Q{q}" for y in range(2027, 2031) for q in range(1, 5)]


def series(Pd, cfg, grid, c_A, base):
    """China-only delay (months) per run and quarter end, end-2026 .. end-2030, for one state."""
    from model import bseries
    from model.phase2 import lag_basis

    run = bseries._china(Pd, cfg, grid, c_A, base)
    qs = grid.quarter_steps
    zs, z0 = bseries._level(run, "installed")[:, qs], bseries._level(base, "installed")[:, qs]
    return 3 * bseries.lag(zs, z0, lag_basis(cfg))[0][:, : A.END2030 + 1]


def main(argv=None):
    """Run the package and US-only states per seed and write A23T_series.csv and A23T_meta.json."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=2000)
    a = ap.parse_args(argv)
    from model import bseries

    t0 = time.time()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    gb, cfg0, table, grid, lib = A.setup()
    policy = "ndaa_fy27_final"
    S = {"pkg": ("realloc_none", None), "usonly": ("realloc_none", "usonly")}
    acc = {k: [] for k in S}
    check = 0.0
    for seed in A.SEEDS:
        P = gb.batch_P(table, cfg0, seed, a.n)
        base = None
        for s, (realloc, ov) in S.items():
            c_A, cfg = A.state_inputs(gb, lib, cfg0, policy, realloc, ov, None, bseries.derived(P, cfg0))
            Pd = bseries.derived(P, cfg)
            base = base if base is not None else bseries._china(Pd, cfg, grid, None, None)
            x = series(Pd, cfg, grid, c_A, base)
            if seed == 1:
                check = max(check, float(np.max(np.abs(x[:, A.END2030] - A.end2030(Pd, cfg, grid, c_A, base)))))
            acc[s].append(x)
        print(f"seed {seed} ({time.time() - t0:.0f} s)", flush=True)
    if not check <= A.TOL:
        raise SystemExit(f"end-2030 column differs from a23_a27_states.end2030 by {check:g}")
    X = {k: np.concatenate(v) for k, v in acc.items()}
    X["loss"] = X["usonly"] - X["pkg"]
    rows = []
    for k, x in X.items():
        for j, lab in enumerate(LABELS):
            q = np.nanquantile(x[:, j], A.QS)
            rows.append(dict(series=k, step=j, label=lab, n=int(np.isfinite(x[:, j]).sum()), **{f"p{int(100 * p):02d}": v for p, v in zip(A.QS, q)}))
    pd.DataFrame(rows).to_csv(out / "A23T_series.csv", index=False)
    meta = dict(
        fig="a23t",
        policy=policy,
        states={k: list(v) for k, v in S.items()},
        seeds=list(A.SEEDS),
        n=len(X["pkg"]),
        build=a.build,
        run_id=f"artfig2-a23t seeds 1-5 n {len(X['pkg'])} (model {a.build}, {policy}, realloc none, R0, China only)",
        end2030_check_max_abs=check,
        seconds=round(time.time() - t0),
    )
    (out / "A23T_meta.json").write_text(json.dumps(meta, indent=1))
    print("done", meta["seconds"], flush=True)


if __name__ == "__main__":
    main()
