"""D-RS-BU-01b item 1, extended by D-RS-BU-01c item 1 (review finding BU-F01): how far the baseline moves under model.bu_calib,
EVERY leaf of the full baseline output (bchina.simulate full=True), on the grid's draw index (parity.py's _setup, seed 1, consistent).

Per mode (reported, reported_group) against off, per numeric leaf: the largest |new - off| over draws and steps, that relative to the
leaf's own largest finite |off| (scaled_move), the share of values that differ at all, and a class (moves: scaled_move > 1e-12;
rounding otherwise). The part flows (a, m, exog.a / exog.m0, S, Q, wear_util) move because the wear sets consumption and so the
policy orders; every scenario reads the baseline's exog as its supply paths. Writes validation/restructure/bu/BU_BASELINE_MOVE.csv.

    python validation/restructure/bu/bu_baseline_move.py [--n 200]
"""

from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
_spec = importlib.util.spec_from_file_location("b4a_parity", ROOT / "validation/restructure/b4a/parity.py")
b4a = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b4a)


def main():
    """Measure every baseline leaf's move under each bu_calib mode and write BU_BASELINE_MOVE.csv."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    from model import bchina

    P, grid, groups = b4a._setup(a.seed, a.n, "consistent")
    cfg = groups[0][0]

    def leaves(o, path=""):
        if isinstance(o, dict):
            for k, v in o.items():
                yield from leaves(v, f"{path}.{k}" if path else str(k))
        elif isinstance(o, np.ndarray) and o.dtype.kind in "biuf":
            yield path, o.astype(float)

    runs = {}
    for mode in ("off", "reported", "reported_group"):
        cfg["model"]["bu_calib"] = mode
        runs[mode] = dict(leaves(bchina.simulate(P, cfg, grid, full=True)))
    rows = []
    for mode in ("reported", "reported_group"):
        for k, x in runs["off"].items():
            y = runs[mode].get(k)
            if y is None or y.shape != x.shape:
                rows.append(dict(mode=mode, leaf=k, top=k.split(".")[0], status="missing or reshaped", draws=a.n, seed=a.seed))
                continue
            fin = np.isfinite(x) & np.isfinite(y)
            d = np.abs(y - x)[fin]
            scale = float(np.max(np.abs(x[fin]))) if fin.any() else 0.0
            mx = float(d.max()) if d.size else 0.0
            sm = mx / scale if scale > 0 else (np.inf if mx > 0 else 0.0)
            rows.append(
                dict(
                    mode=mode,
                    leaf=k,
                    top=k.split(".")[0],
                    max_abs_diff=mx,
                    leaf_scale=scale,
                    scaled_move=sm,
                    share_differ=float(np.mean(d > 0)) if d.size else 0.0,
                    nan_pattern_same=bool(np.array_equal(np.isnan(x), np.isnan(y))),
                    status="moves" if sm > 1e-12 else "rounding",
                    draws=a.n,
                    seed=a.seed,
                )
            )
    d = pd.DataFrame(rows)
    d = d.sort_values(["mode", "scaled_move"], ascending=[True, False])
    d.to_csv(ROOT / "validation/restructure/bu/BU_BASELINE_MOVE.csv", index=False, float_format="%.6g")
    print(d.groupby(["mode", "status"]).size().to_string())
    print(d.groupby(["mode", "top"]).scaled_move.max().to_string())
    print(d.head(8)[["mode", "leaf", "scaled_move"]].to_string())


if __name__ == "__main__":
    main()
