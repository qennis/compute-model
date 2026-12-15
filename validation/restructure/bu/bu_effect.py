"""D-RS-BU-01 item 5, D-RS-BU-01a item 3: the bu re-measure's effect table, pipeline/restructure/pt_headline.py's draws.

Lead slice (p central, defect-limited operating point), pair M x TC, installed compute, configs/toy.yaml, seed 1 x 1,000 draws
(core.sample, sampled once: every run reads the same draws). China, West and relative delay in months at quarters 8 / 16 / 28 per draw;
p05 / p50 / p95 / mean of old and new and of the paired difference new - old on the same draws. Runs (model settings over the default):
  default        fleet_wear consistent, bu_calib off (the default)
  cal            bu_calib reported (D-RS-BU-01: each chain's most-utilised group's wear at u* = 1 / (1 + h))
  calg           bu_calib reported_group (D-RS-BU-01a: every group's wear at u*)
  by_group, shared                       the wear slices, uncalibrated
  cal_by_group, cal_shared, calg_by_group, calg_shared   the wear slices under each calibration
Comparisons: the gap's effect (default -> cal, default -> calg; and within each slice), the slices' sizes under each calibration and
uncalibrated (the "slices bracket the gap" question). Writes validation/restructure/bu/BU_EFFECT.csv.

    python validation/restructure/bu/bu_effect.py [--n 1000] [--seed 1]
"""

from __future__ import annotations

import argparse
import copy
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
PAIR = ("M", "TC")
QS = (8, 16, 28)
RUNS = {
    "default": {},
    "cal": {"bu_calib": "reported"},
    "calg": {"bu_calib": "reported_group"},
    "by_group": {"fleet_wear": "by_group"},
    "shared": {"fleet_wear": "shared"},
    "cal_by_group": {"bu_calib": "reported", "fleet_wear": "by_group"},
    "cal_shared": {"bu_calib": "reported", "fleet_wear": "shared"},
    "calg_by_group": {"bu_calib": "reported_group", "fleet_wear": "by_group"},
    "calg_shared": {"bu_calib": "reported_group", "fleet_wear": "shared"},
}
COMPARE = [
    ("gap", "default", "cal"),
    ("gap", "default", "calg"),
    ("gap_within_slice", "by_group", "cal_by_group"),
    ("gap_within_slice", "shared", "cal_shared"),
    ("gap_within_slice", "by_group", "calg_by_group"),
    ("gap_within_slice", "shared", "calg_shared"),
    ("slice_uncalibrated", "default", "by_group"),
    ("slice_uncalibrated", "default", "shared"),
    ("slice_under_cal", "cal", "cal_by_group"),
    ("slice_under_cal", "cal", "cal_shared"),
    ("slice_under_calg", "calg", "calg_by_group"),
    ("slice_under_calg", "calg", "calg_shared"),
]


def main(argv=None) -> None:
    """Run every model setting on the same draws and write BU_EFFECT.csv."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args(argv)
    from model import batch, bseries, core, phase2
    from model.p6out import LEAD, slice_cfg

    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    cfg["params_dir"] = str(ROOT / cfg["params_dir"])
    c0 = slice_cfg(dict(cfg, phase2=dict(cfg["phase6"])), *LEAD)
    grid = core.make_grid(c0["horizon"])
    table = core.apply_overrides(core.load_params(c0["params_dir"]), c0.get("overrides"))
    phase2._CUT_HIGH["v"] = core.ranged(table).get("scenario.cut_start_q", (0, 0, float(table.value_central["scenario.cut_start_q"])))[2]
    names, X = core.sample(table, a.n, a.seed, *core.sampling_args(c0))
    P = batch.values_batch(table, names, X)
    out = {}
    for lab, ov in RUNS.items():
        c = copy.deepcopy(c0)
        c["model"].update(ov)
        bseries._MODULES.clear()
        ser, _ = bseries.series(P, c, grid, [PAIR])
        s = ser[PAIR]
        out[lab] = {
            "china": np.array(s["delay_china_installed"][:, list(QS)]),
            "west": np.array(s["delay_west_installed"][:, list(QS)]),
            "relative": np.array(s["relative_installed"][:, list(QS)]),
        }
        print(lab, "relative p50 q8/16/28:", np.round(np.median(out[lab]["relative"], axis=0), 3), flush=True)
    rows = []
    for kind, o, n in COMPARE:
        for side in ("china", "west", "relative"):
            for j, q in enumerate(QS):
                r = dict(comparison=kind, old=o, new=n, old_model=str(RUNS[o]) or "{}", new_model=str(RUNS[n]), pair=f"{PAIR[0]} x {PAIR[1]}", q=q, side=side)
                for which, lab in (("old", o), ("new", n)):
                    v = out[lab][side][:, j]
                    p05, p50, p95 = np.percentile(v, [5, 50, 95])
                    r.update({f"{which}_p05": p05, f"{which}_p50": p50, f"{which}_p95": p95, f"{which}_mean": v.mean()})
                d = out[n][side][:, j] - out[o][side][:, j]
                r.update(
                    paired_diff_p50=float(np.median(d)),
                    paired_diff_p05=float(np.percentile(d, 5)),
                    paired_diff_p95=float(np.percentile(d, 95)),
                    paired_diff_mean=float(d.mean()),
                    share_draws_up=float(np.mean(d > 1e-9)),
                    share_draws_down=float(np.mean(d < -1e-9)),
                )
                rows.append(r)
    sha = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--untracked-files=no"], capture_output=True, text=True).stdout.strip()
    df = pd.DataFrame(rows).assign(seed=a.seed, draws=a.n, git=sha + ("+wt" if dirty else ""))
    df.to_csv(ROOT / "validation/restructure/bu/BU_EFFECT.csv", index=False, float_format="%.6g")
    print(df[["old", "new", "side", "q", "old_p50", "new_p50", "paired_diff_p50", "paired_diff_p05", "paired_diff_p95"]].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
