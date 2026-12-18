"""QA-A3 Q4: per-draw decomposition of the US fold's end-2030 China delay (China only, R0, realloc none). In-memory c_A overrides only."""

import sys
import json
import numpy as np
import pandas as pd

from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # this checkout's rgnum/src (was the cutstart worktree's copy; D-RS-RELCLEAN-02)
from pipeline.paths import require  # noqa: E402

from rgids import GRID_RUN, QEXPORT, RGNUM_OUT  # noqa: E402,F401  (packenv run identity; MATCH_RGNUM_OUT, MATCH_QEXPORT, MATCH_GRID_RUN)

QA3 = RGNUM_OUT / "qa3"  # outputs (D-RS-RELCLEAN-02: pipeline.paths); default <data_dir>/rgnum_bb59b233/qa3
import a23_a27_states as st
from model import bseries

gb, cfg0, table, grid, lib = st.setup()
SEEDS = (1, 2, 3, 4, 5)
N = 2000
QX = str(
    require(
        QEXPORT,  # default <data_dir>/qexport/grid-20261209-bb59b233
        f"the per-draw export of {GRID_RUN}",
        "the grid.build --export-series command in grid/GRID_MANIFEST.json",
    )
)
c0, cfg = st.state_inputs(gb, lib, cfg0, "match_ndaa10323_fold", "realloc_none", None, None)
print({k: v for k, v in c0.items() if k.startswith(("concession", "relief", "cert_extra", "covered", "service"))})
fa = gb._mi(lib, "match_fold_allies").c_A
ease = {k: v for k, v in fa.items() if k.startswith("ease")}
print(ease)


def S(**kw):
    """A copy of the base c_A with the keys in _drop removed and the given keys set."""
    c = dict(c0)
    drop = kw.pop("_drop", ())
    for k in drop:
        c.pop(k, None)
    c.update(kw)
    return c


states = {
    "fold": S(),
    "f_prob1": S(concession_prob=1.0),
    "f_prob1_q0": S(concession_prob=1.0, concession_q=0.0),
    "f_prob1_q0_relief1": S(concession_prob=1.0, concession_q=0.0, **{"relief:goods": 1.0, "relief:service": 1.0}),
    "f_prob1_q0_relief1_allies": S(concession_prob=1.0, concession_q=0.0, _drop=("relief_levers",), **{"relief:goods": 1.0, "relief:service": 1.0}),
    # reverse order
    "r_allies": S(_drop=("relief_levers",)),
    "r_allies_relief1": S(_drop=("relief_levers",), **{"relief:goods": 1.0, "relief:service": 1.0}),
    "r_allies_relief1_q0": S(_drop=("relief_levers",), concession_q=0.0, **{"relief:goods": 1.0, "relief:service": 1.0}),
    # indicative fold with allies following (match_fold_allies' ease keys on the Sec. 10323 fold)
    "fold_allies_ind": S(**ease),
}
rows = []
chk = {}
for seed in SEEDS:
    P = gb.batch_P(table, cfg0, seed, N)
    Pd = bseries.derived(P, cfg)
    base = bseries._china(Pd, cfg, grid, None, None)
    out = {"seed": np.full(N, seed), "draw": np.arange(N)}
    for name, c in states.items():
        out[name] = st.end2030(Pd, cfg, grid, c, base) if False else None
        run = bseries._china(Pd, cfg, grid, c, base)
        qs = grid.quarter_steps
        out[name] = (
            3
            * bseries.lag(
                bseries._level(run, "installed")[:, qs],
                bseries._level(base, "installed")[:, qs],
                __import__("model.phase2", fromlist=["lag_basis"]).lag_basis(cfg),
            )[0][:, 16]
        )
    z = np.load(f"{QX}/match_ndaa10323_fold+retal_tcf/s{seed}.npz")
    chk[seed] = float(np.nanmax(np.abs(z["delay_china_installed"][:, 16] - out["fold"])))
    out["qx_fold"] = z["delay_china_installed"][:, 16]
    out["qx_10323"] = np.load(f"{QX}/match_ndaa10323+retal_tc/s{seed}.npz")["delay_china_installed"][:, 16]
    out["qx_pkg"] = np.load(f"{QX}/ndaa_fy27_final+retal_tc/s{seed}.npz")["delay_china_installed"][:, 16]
    out["fold_u"] = np.asarray(Pd["fold.u"], float)
    out["fold_prob"] = np.asarray(Pd["fold.prob"], float)
    out["fold_q"] = np.asarray(Pd["fold.q"], float)
    rows.append(pd.DataFrame(out))
    print("seed", seed, "parity gap", chk[seed], flush=True)
D = pd.concat(rows, ignore_index=True)
D.to_csv(str(QA3 / "q4_draws.csv"), index=False)
json.dump(chk, open(str(QA3 / "q4_checks.json"), "w"))
