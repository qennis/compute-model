"""D-RS-B4W-01: the off-proof. model.fleet_wear shared (the default) against the tree before B4w, byte for byte.

dump: on the grid's draw index (grid.build.setup / batch_P, the lead slice; seed and n as given), the registered pairs (match_s4281 +
retal_tc, match_fold + retal_tcf) x realloc_none / mix / floor / full through model.bseries.series, capturing every China and West run
(the baseline and each scenario: every array leaf of the engines' outputs) and every series of every pair, to one .npz.
compare: two dumps, leaf by leaf (np.array_equal on the raw bytes' dtype and shape, NaN equal to NaN), to a CSV.

    python validation/restructure/b4w/offproof.py dump OUT.npz [--seed 1] [--n 2000]      # run from each tree's root
    python validation/restructure/b4w/offproof.py compare A.npz B.npz CSV
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
REALLOC = ("realloc_none", "realloc_mix", "realloc_floor", "realloc_full")


def _leaves(x, path, out):
    if isinstance(x, dict):
        for k, v in x.items():
            _leaves(v, f"{path}.{k}", out)
    elif isinstance(x, (list, tuple)) and x and not isinstance(x[0], (int, float, np.number)):
        for j, v in enumerate(x):
            _leaves(v, f"{path}[{j}]", out)
    elif x is not None and not callable(x):
        a = np.asarray(x)
        if a.dtype.kind in "biufUS" or a.dtype == object:
            out[path] = a.astype(str) if a.dtype == object else a


def dump(out_file, seed, n):
    """Run the registered pairs and save every engine leaf and series to one .npz."""
    from grid import build as gb
    from model import bseries
    from pipeline.restructure import policy_run as pr

    cfg0, table, grid, lib = gb.setup()
    pr.set_cut_high(table)
    P_ = gb.plan(lib, cfg0)
    cs = [c for c in P_["core"] if (c["policy"], c["retal"]) in (gb.HEADLINE, gb.FOLD_PAIR) and len(c["responses"]) == 1 and c["responses"][0] in REALLOC]
    assert len(cs) == 8
    by = {}
    for c in cs:
        by.setdefault(json.dumps(c["cfg_model"], sort_keys=True), []).append(c)
    store = {}
    P = gb.batch_P(table, cfg0, seed, n)
    for gi, grp in enumerate(by.values()):
        allied = {gb._scen(c): c["c_A"] for c in grp}
        retal = {"R0": {}}
        for c in grp:
            retal[c["retal"]] = dict(gb._mi(lib, c["retal"]).c_Z)
        pairs = list(dict.fromkeys((gb._scen(c), c["retal"]) for c in grp))
        cfg = dict(
            cfg0,
            model=dict(cfg0["model"], **grp[0]["cfg_model"]),
            phase2={"headline": pairs[0][0], "allied": allied, "retaliation": retal, "report": {"grid": [list(p) for p in pairs]}},
        )
        with gb._Capture() as cap:
            ser, info = bseries.series(P, cfg, grid, pairs)
        base_z, base_w, cz, cw = cap.runs
        _leaves(base_z, f"g{gi}|china|base", store)
        _leaves(base_w, f"g{gi}|west|base", store)
        for a, z in cz.items():
            _leaves(z, f"g{gi}|china|{a}", store)
        for k, w in cw.items():
            _leaves(w, f"g{gi}|west|{k}", store)
        for (a, r), s in ser.items():
            _leaves(s, f"g{gi}|series|{a}|{r}", store)
        for col in info.columns:
            store[f"g{gi}|info|{col}"] = np.asarray(info[col].astype(str) if info[col].dtype == object else info[col])
    np.savez(out_file, **store)
    print(f"{len(store)} leaves -> {out_file}")


def compare(a_file, b_file, csv):
    """Compare two dumps leaf by leaf and write the result to a CSV."""
    A, B = np.load(a_file, allow_pickle=True), np.load(b_file, allow_pickle=True)  # our own dumps
    rows = []
    for k in sorted(set(A.files) | set(B.files)):
        if k not in A.files or k not in B.files:
            rows.append(dict(leaf=k, status="missing in " + ("A" if k not in A.files else "B"), size=0))
            continue
        x, y = A[k], B[k]
        same = (
            x.dtype == y.dtype
            and x.shape == y.shape
            and (np.array_equal(x, y, equal_nan=x.dtype.kind == "f") if x.dtype.kind in "biuf" else np.array_equal(x, y))
        )
        if same and x.dtype.kind == "f":
            same = x.tobytes() == y.tobytes() or np.array_equal(x, y, equal_nan=True)
        rows.append(dict(leaf=k, status="identical" if same else "DIFFERS", size=int(x.size)))
    d = pd.DataFrame(rows)
    d.to_csv(csv, index=False)
    print(d.status.value_counts().to_string())


def main():
    """Command-line entry point: dump or compare."""
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["dump", "compare"])
    ap.add_argument("files", nargs="+")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--n", type=int, default=2000)
    a = ap.parse_args()
    if a.cmd == "dump":
        dump(a.files[0], a.seed, a.n)
    else:
        compare(*a.files)


if __name__ == "__main__":
    main()
