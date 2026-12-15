"""Driver check: LAGFIX-06's share of the final numbers. Same runs at the final code, China delay read with
model.lag_rule lagfix06 (final) and lagfix02 (the rule before); parity of the lagfix06 read to the final qexport.
Usage: python lagfix_attr.py QEXPORT OUT_CSV"""

import sys
import numpy as np
import pandas as pd

from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # this checkout's rgnum/src (was the cutstart worktree's copy; D-RS-RELCLEAN-02)
import a23_a27_states as st  # noqa: E402
from model import bseries  # noqa: E402
from model.phase2 import lag_basis  # noqa: E402

QX, OUT = sys.argv[1], sys.argv[2]
gb, cfg0, table, grid, lib = st.setup()
STATES = [
    ("ndaa_fy27_final", "realloc_none", "ndaa_fy27_final+retal_tc"),
    ("match_ndaa10323", "realloc_none", "match_ndaa10323+retal_tc"),
    ("match_ndaa10323_fold", "realloc_none", "match_ndaa10323_fold+retal_tcf"),
    ("match_ndaa10323_fold_allies", "realloc_none", "match_ndaa10323_fold_allies+retal_tcf"),
    ("ndaa_fy27_final_h200", "realloc_none", "ndaa_fy27_final_h200+retal_tc"),
    ("match_s4281", "realloc_none", "match_s4281+retal_tc"),
    ("ndaa_fy27_final", "realloc_floor", "ndaa_fy27_final+retal_tc+realloc_floor"),
    ("ndaa_fy27_final", "realloc_mix", "ndaa_fy27_final+retal_tc+realloc_mix"),
    ("ndaa_fy27_final", "realloc_full", "ndaa_fy27_final+retal_tc+realloc_full"),
]
rows = []
for pol, rl, combo in STATES:
    D = {"lagfix06": [], "lagfix02": []}
    gap = 0.0
    for seed in (1, 2, 3, 4, 5):
        P = gb.batch_P(table, cfg0, seed, 2000)
        c, cfg = st.state_inputs(gb, lib, cfg0, pol, rl, None, None)
        Pd = bseries.derived(P, cfg)
        base = bseries._china(Pd, cfg, grid, None, None)
        run = bseries._china(Pd, cfg, grid, c, base)
        qs = grid.quarter_steps
        for r in D:
            D[r].append(3 * bseries.lag(bseries._level(run, "installed")[:, qs], bseries._level(base, "installed")[:, qs], lag_basis(cfg), r)[0][:, :17])
        e = np.load(f"{QX}/{combo}/s{seed}.npz")["delay_china_installed"]
        gap = max(gap, float(np.nanmax(np.abs(np.where(np.isnan(e), 0, e) - np.where(np.isnan(e), 0, D["lagfix06"][-1])))))
    a, b = (np.concatenate(D[r]) for r in ("lagfix06", "lagfix02"))
    for step in range(a.shape[1]):
        qa, qb = np.quantile(a[:, step], [0.05, 0.5, 0.95]), np.quantile(b[:, step], [0.05, 0.5, 0.95])
        rows.append(
            dict(
                combo=combo,
                step=step,
                parity_gap_vs_qexport=gap,
                p05_06=qa[0],
                p50_06=qa[1],
                p95_06=qa[2],
                p05_02=qb[0],
                p50_02=qb[1],
                p95_02=qb[2],
                mean_06=a[:, step].mean(),
                mean_02=b[:, step].mean(),
                max_abs_cell=float(np.max(np.abs(a[:, step] - b[:, step]))),
            )
        )
    print(combo, "parity", gap, flush=True)
T = pd.DataFrame(rows)
T.to_csv(OUT, index=False)
print(T[T.step.isin([4, 8, 16])].round(3).to_string())
