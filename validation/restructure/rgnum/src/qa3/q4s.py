"""QA-A3 Q4 Shapley: 4 levers (P fold in every run, T fold at the cut, R US relief full, A allied levers relieved), 16 states, per draw."""

import sys
import itertools
import math
import numpy as np
import pandas as pd

from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # this checkout's rgnum/src (was the cutstart worktree's copy; D-RS-RELCLEAN-02)
import pipeline.paths  # noqa: E402,F401  (the repo root on the path; data_dir via rgids)

from rgids import GRID_RUN, QEXPORT, RGNUM_OUT  # noqa: E402,F401  (packenv run identity; MATCH_RGNUM_OUT, MATCH_QEXPORT, MATCH_GRID_RUN)

QA3 = RGNUM_OUT / "qa3"  # outputs (D-RS-RELCLEAN-02: pipeline.paths); default <data_dir>/rgnum_bb59b233/qa3
import a23_a27_states as st
from model import bseries
from model.phase2 import lag_basis

gb, cfg0, table, grid, lib = st.setup()
N = 2000
c0, cfg = st.state_inputs(gb, lib, cfg0, "match_ndaa10323_fold", "realloc_none", None, None)
L = "PTRA"


def cA(S):
    """The c_A of a lever set S (letters P, T, R, A switched on)."""
    c = dict(c0)
    if "P" in S:
        c["concession_prob"] = 1.0
    if "T" in S:
        c["concession_q"] = 0.0
    if "R" in S:
        c["relief:goods"] = 1.0
        c["relief:service"] = 1.0
    if "A" in S:
        c.pop("relief_levers")
    return c


subsets = ["".join(s) for k in range(5) for s in itertools.combinations(L, k)]
V = {S: [] for S in subsets}
for seed in (1, 2, 3, 4, 5):
    P = gb.batch_P(table, cfg0, seed, N)
    Pd = bseries.derived(P, cfg)
    base = bseries._china(Pd, cfg, grid, None, None)
    qs = grid.quarter_steps
    for S in subsets:
        run = bseries._china(Pd, cfg, grid, cA(S), base)
        V[S].append(3 * bseries.lag(bseries._level(run, "installed")[:, qs], bseries._level(base, "installed")[:, qs], lag_basis(cfg))[0][:, 16])
    print("seed", seed, flush=True)
V = {S: np.concatenate(v) for S, v in V.items()}
n = 4
phi = {}
key = lambda s: "".join(x for x in L if x in s)
for i in L:
    acc = 0
    for S in subsets:
        if i in S:
            continue
        w = math.factorial(len(S)) * math.factorial(n - len(S) - 1) / math.factorial(n)
        acc = acc + w * (V[key(S)] - V[key(S + i)])  # delay removed by switching lever i off (relieving it)
    phi[i] = acc
D = pd.DataFrame({**{f"phi_{i}": phi[i] for i in L}, **{f"V_{S or 'none'}": V[S] for S in subsets}})
D.to_csv(str(QA3 / "q4_shapley.csv"), index=False)
for i in L:
    print(i, np.round([np.median(phi[i]), np.mean(phi[i]), np.quantile(phi[i], 0.05), np.quantile(phi[i], 0.95)], 3))
print("sum check", np.max(np.abs(sum(phi.values()) - (V[""] - V["PTRA"]))))
