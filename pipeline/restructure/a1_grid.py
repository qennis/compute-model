"""Partial grid of the policy entries: the China months of every runnable policy entry (status example), alone (combo = the entry; R0), at the
quarters since the cut 4, 8, 12, 16, 28, per draw over the shared index's 10,000 draws, from the library path's arrays
(a1_repro new). Writes grid/parts/a1_policies.csv and prints the 16-quarter rows.

  python -m pipeline.restructure.a1_grid --arrays <dir with new*_s<seed>_n2000.npz> --run-id <id> [--out grid/parts/a1_policies.csv]

Grade D on every cell: the China core's path reads grade-D rows (the drift and service rows among them), the weakest input on
the cell's path. Status ok for a migrated entry (its numbers are the config text's, D-RS-A1-02); provisional for a new policy whose
mapping is a first pass (D-RS-A1-03).
"""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

import numpy as np

from grid import GridWriter, read_grid
from pipeline.restructure import policy_run as pr

HORIZONS = (4, 8, 12, 16, 28)
SEEDS = (1, 2, 3, 4, 5)
NEW = ("pol_el_cxmt_huahong", "pol_immersion_sales_ban_all")


def load(arrays: Path, prefix: str) -> dict:
    """One prefix's arrays, concatenated over the seeds."""
    parts = [np.load(arrays / f"{prefix}_s{s}_n2000.npz") for s in SEEDS]
    return {k: np.concatenate([p[k] for p in parts]) for k in parts[0].files}


def main(argv=None):
    """Write the partial grid rows from the arrays."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--arrays", required=True)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--out", default=str(pr.ROOT / "grid" / "parts" / "a1_policies.csv"))
    a = ap.parse_args(argv)
    arrays = Path(a.arrays)
    res = {**load(arrays, "new"), **load(arrays, "newpol")}
    sha = subprocess.run(["git", "rev-parse", "--short=12", "HEAD"], capture_output=True, text=True, cwd=pr.ROOT).stdout.strip()
    w = GridWriter(run_id=a.run_id, module_sha=sha, n_draws=len(SEEDS) * 2000)
    lib = pr.library()
    for entry in lib.ids(kind="policy", status="example"):
        status = "provisional" if entry in NEW else "ok"
        for m, line in pr.GRID_LINE.items():
            x = res[f"{entry}|delay_china_{m}"]
            for k in HORIZONS:
                w.add(entry, entry, "china", "months", line, k, x[:, k], grade="D", status=status)
    out = w.write(a.out)
    g = read_grid(out)
    q16 = g[(g.horizon == "q16") & (g.line == "delay_installed")][["entry", "p05", "p50", "p95", "mean", "share_over_1m", "share_over_3m", "status"]]
    print(q16.to_string(index=False, float_format="{:.2f}".format))
    print(f"{len(g)} rows -> {out}")


if __name__ == "__main__":
    main()
