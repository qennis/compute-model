"""D-RS-BU-01a item 1: the baseline's utilisation and wear utilisation by group, bu_calib off / reported / reported_group.

The grid's draw index (validation/restructure/b4a/parity.py's _setup: grid.build.setup, batch_P seed 1, the lead slice, the headline
pair's model settings), model.fleet_wear consistent; bchina full baseline. Per mode, group and quarter t (0, 8, 16, 28): p05 / p50 / p95
of util (the model's, unchanged by the flag) and of wear_util (what the part pools wear at), the share of draws where the group binds
the AI chain, and u* = 1 / (1 + fleet.rest.headroom). Writes validation/restructure/bu/BU_DIAG.csv.

    python validation/restructure/bu/bu_diag.py [--n 200]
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
    """Tabulate utilisation and wear utilisation by group and mode; write BU_DIAG.csv."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    from model import bchina

    P, grid, groups = b4a._setup(a.seed, a.n, "consistent")
    cfg = groups[0][0]
    ustar = 1.0 / (1.0 + np.asarray(P["fleet.rest.headroom"], dtype=float))
    rows = []
    for mode in ("off", "reported", "reported_group"):
        cfg["model"]["bu_calib"] = mode
        bb = bchina.simulate(P, cfg, grid, full=True)
        chains = {g: v["chain"] for g, v in cfg["china"]["groups"].items()}
        for t in (0, 8, 16, 28):
            for g in bb["util"]:
                u, w = bb["util"][g][:, t], bb["wear_util"][g][:, t]
                rows.append(
                    dict(
                        mode=mode,
                        group=g,
                        chain=chains.get(g, ""),
                        q=t,
                        util_p05=np.quantile(u, 0.05),
                        util_p50=np.median(u),
                        util_p95=np.quantile(u, 0.95),
                        wear_p05=np.quantile(w, 0.05),
                        wear_p50=np.median(w),
                        wear_p95=np.quantile(w, 0.95),
                        binds_share=float(np.mean(bb["bind"][:, t] == g)),
                        ustar_p05=np.quantile(ustar, 0.05),
                        ustar_p50=np.median(ustar),
                        ustar_p95=np.quantile(ustar, 0.95),
                        draws=a.n,
                        seed=a.seed,
                    )
                )
        bb = None
    d = pd.DataFrame(rows)
    d.to_csv(ROOT / "validation/restructure/bu/BU_DIAG.csv", index=False, float_format="%.6g")
    print(d[["mode", "group", "q", "util_p50", "wear_p50", "binds_share"]].to_string())


if __name__ == "__main__":
    main()
