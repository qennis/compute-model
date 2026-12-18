"""QA-A3 addendum 3: 5-switch per-run Shapley on match_ndaa10323_fold_allies (P prob 1, T US fold at the cut, R US relief 1, A allied levers relieved, E ally ease keys off)."""

import sys
import itertools
import math
import numpy as np
import pandas as pd

from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # this checkout's rgnum/src (was the cutstart worktree's copy; D-RS-RELCLEAN-02)
from pipeline.paths import require  # noqa: E402

from rgids import GRID_RUN, QEXPORT, RGNUM_OUT  # noqa: E402,F401  (packenv run identity; MATCH_RGNUM_OUT, MATCH_QEXPORT, MATCH_GRID_RUN)

QA3 = RGNUM_OUT / "qa3"  # outputs (D-RS-RELCLEAN-02: pipeline.paths); default <data_dir>/rgnum_bb59b233/qa3
import a23_a27_states as st
from model import bseries
from model.phase2 import lag_basis

gb, cfg0, table, grid, lib = st.setup()
N = 2000
QX = str(
    require(
        QEXPORT,  # default <data_dir>/qexport/grid-20261209-bb59b233
        f"the per-draw export of {GRID_RUN}",
        "the grid.build --export-series command in grid/GRID_MANIFEST.json",
    )
)
OUT = str(QA3) + "/"
c0, cfg = st.state_inputs(gb, lib, cfg0, "match_ndaa10323_fold_allies", "realloc_none", None, None)
L = "PTRAE"


def cA(S):
    """The c_A of a switch set S (letters P, T, R, A, E switched on)."""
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
    if "E" in S:
        for k in [k for k in c if k.startswith("ease_")]:
            c.pop(k)
    return c


subsets = ["".join(s) for k in range(6) for s in itertools.combinations(L, k)]
V = {S: [] for S in subsets}
chk = []
qxf = []
for seed in (1, 2, 3, 4, 5):
    P = gb.batch_P(table, cfg0, seed, N)
    Pd = bseries.derived(P, cfg)
    base = bseries._china(Pd, cfg, grid, None, None)
    qs = grid.quarter_steps
    for S in subsets:
        run = bseries._china(Pd, cfg, grid, cA(S), base)
        V[S].append(3 * bseries.lag(bseries._level(run, "installed")[:, qs], bseries._level(base, "installed")[:, qs], lag_basis(cfg))[0][:, 16])
    z = np.load(f"{QX}/match_ndaa10323_fold_allies+retal_tcf/s{seed}.npz")["delay_china_installed"][:, 16]
    z2 = np.load(f"{QX}/match_ndaa10323_fold+retal_tcf/s{seed}.npz")["delay_china_installed"][:, 16]
    chk.append((np.max(np.abs(z - V[""][-1])), np.max(np.abs(z2 - V["E"][-1]))))
    qxf.append(z2)
    print("seed", seed, "parity fold_allies, fold(E)", chk[-1], flush=True)
V = {S: np.concatenate(v) for S, v in V.items()}
key = lambda s: "".join(x for x in L if x in s)
n = 5
phi = {}
for i in L:
    acc = 0
    for S in subsets:
        if i in S:
            continue
        w = math.factorial(len(S)) * math.factorial(n - len(S) - 1) / math.factorial(n)
        acc = acc + w * (V[key(S)] - V[key(S + i)])
    phi[i] = acc
D = pd.DataFrame({**{f"phi_{i}": phi[i] for i in L}, "fold_allies": V[""], "fold": V["E"], "all_on": V["PTRAE"]})
D.to_csv(OUT + "q4fa_shapley.csv", index=False)
err = np.abs(sum(phi.values()) - V[""])
print("max abs err", err.max(), "max |all_on|", np.abs(V["PTRAE"]).max())
print("mean fold_allies", V[""].mean(), "median", np.median(V[""]), np.quantile(V[""], [0.05, 0.95]))
for i in L:
    x = phi[i]
    print(i, "mean %.3f med %.3f p05 %.3f p95 %.3f" % (x.mean(), np.median(x), np.quantile(x, 0.05), np.quantile(x, 0.95)))
d = V["E"] - V[""]
print("fold - fold_allies per run mean %.3f med %.3f p95 %.3f" % (d.mean(), np.median(d), np.quantile(d, 0.95)))
