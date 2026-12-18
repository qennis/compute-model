"""PILZ merge, integration lane (items 4 and 5): dump China's outputs on the reference combo (ndaa_fy27_final: the no-new-controls
baseline and the package run, the article's code path grid.build.setup / batch_P / bseries._china) for a reduced draw set, so the
merged tree at the old flag values can be compared bit for bit with release-clean (ed1c2050).

Usage (repo root of the tree to dump): PYTHONPATH=$PWD OMP_NUM_THREADS=1 python -W ignore <this file> --out FILE.npz
    [--n 500] [--seed 1] [--model '{"smuggled_anchor": "fab"}']   (--model: model keys set on top of the config and the combo's)."""

from __future__ import annotations

import argparse
import json
import os

os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np  # noqa: E402

PKG = "ndaa_fy27_final"
KEYS = ("C", "N_Z", "made", "chip_rate")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=500)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--model", default="{}")
    a = ap.parse_args(argv)
    from grid import build as gb
    from model import bseries
    from pipeline.restructure import policy_run as pr

    cfg0, table, grid, lib = gb.setup()
    pr.set_cut_high(table)
    P = gb.batch_P(table, cfg0, a.seed, a.n)
    mi = gb._mi(lib, PKG)
    cfg = dict(cfg0, model=dict(cfg0["model"], **mi.cfg_model, **json.loads(a.model)))
    Pd = bseries.derived(P, cfg)
    base = bseries._china(Pd, cfg, grid, None, None)
    run = bseries._china(Pd, cfg, grid, dict(mi.c_A), base)
    out = {}
    for arm, z in (("base", base), ("ndaa", run)):
        for k in KEYS:
            if k in z:
                out[f"{arm}:{k}"] = np.asarray(z[k], dtype=float)
    for k, v in P.items():
        x = np.asarray(v)
        if x.dtype.kind in "biuf":
            out[f"P:{k}"] = x.astype(float)
    np.savez_compressed(a.out, **out)
    print("wrote", a.out, len(out), "arrays")


if __name__ == "__main__":
    main()
