"""D-RS-WF6-02 item 2: what a per-country split of China's WF6 share would do on the months side. A what-if, validation
only: no parameter is changed on disk.

The months side has one West WF6 row, west.wf6.china_share (read by channel west.v4_retal.tai_chips under the TAI cases). A split by
destination reaches it only as the use-weighted West average sum_c X_c / sum_c U_c, so the arms differ only by which destinations
count as West fabs (RWFI-005's Jan-Feb 2026 tonnes: TW 30, MY 20.3, JP 6, other 7.7 of 64; the West's 2026 use 6,910 t as
D-RS-WF6-01). Central only; the kept low 0.05 and high 0.9 stay.

Same sampling and series as pipeline/restructure/pt_headline.py (configs/toy.yaml, the lead slice, core.sample seed 1, each row its own
stream, so only west.wf6.china_share's values move between arms), pairs given on the command line. Old = the in-force table; new = each
arm. Writes validation/restructure/wf6/WF6_WHATIF.csv. Usage (repository root):
  python validation/restructure/wf6/wf6_whatif.py --n 2000 --pair M:TC --pair M:TAI
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
QS = (8, 16, 28)
ROW = "west.wf6.china_share"
X = (335.6 + 45 + 100.7) * 12 / 9  # RWFI-004 + RRTL-006-u1, Jan-Sep 2026 annualised, t/yr
C, S, W = 0.30, 0.65, 11000.0  # NFG-011, NFG-014, NFG-017-n1 (D-RS-WF6-01)
USE_WEST = W - (C * W - X) / S  # the West's 2026 use, t/yr
DEST = {"TW": 30.0, "MY": 20.3, "JP": 6.0, "other": 7.7}  # RWFI-005, t, Jan-Feb 2026 (total 64)
TOT = sum(DEST.values())
ARMS = {
    "A1_all_westbound": X / USE_WEST,
    "A2_MY_not_west": X * (TOT - DEST["MY"]) / TOT / USE_WEST,
    "A3_TW_JP_only": X * (DEST["TW"] + DEST["JP"]) / TOT / USE_WEST,
}


def main(argv=None) -> None:
    """Run each arm on the same draws and write WF6_WHATIF.csv."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--pair", action="append", default=[], help="WEST:CHINA, e.g. M:TC")
    a = ap.parse_args(argv)
    pairs = [tuple(p.split(":")) for p in (a.pair or ["M:TC", "M:TAI"])]
    from model import batch, bseries, core, phase2
    from model.p6out import LEAD, slice_cfg

    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    cfg["params_dir"] = str(ROOT / cfg["params_dir"])
    c = slice_cfg(dict(cfg, phase2=dict(cfg["phase6"])), *LEAD)
    grid = core.make_grid(c["horizon"])
    base = core.apply_overrides(core.load_params(c["params_dir"]), c.get("overrides"))
    inforce = "|".join(base.loc[ROW, ["value_low", "value_central", "value_high"]].astype(str))
    tables = {"inforce": base}
    for arm, v in ARMS.items():
        t = base.copy()
        t.loc[ROW, "value_central"] = float(v)
        tables[arm] = t
    out = {}
    for which, table in tables.items():
        phase2._CUT_HIGH["v"] = core.ranged(table).get("scenario.cut_start_q", (0, 0, float(table.value_central["scenario.cut_start_q"])))[2]
        names, Xd = core.sample(table, a.n, a.seed, *core.sampling_args(c))
        P = batch.values_batch(table, names, Xd)
        ser, _ = bseries.series(P, c, grid, pairs)
        out[which] = {
            pr: {
                "china": ser[pr]["delay_china_installed"][:, list(QS)],
                "west": ser[pr]["delay_west_installed"][:, list(QS)],
                "relative": ser[pr]["relative_installed"][:, list(QS)],
            }
            for pr in pairs
        }
        print(which, "done", flush=True)
    rows = []
    for arm in ARMS:
        for pr in pairs:
            for side in ("china", "west", "relative"):
                for j, q in enumerate(QS):
                    r = dict(arm=arm, central_new=round(ARMS[arm], 4), inforce=inforce, pair=f"{pr[0]} x {pr[1]}", q=q, side=side)
                    for which, lab in (("inforce", "old"), (arm, "new")):
                        v = out[which][pr][side][:, j]
                        p05, p50, p95 = np.percentile(v, [5, 50, 95])
                        r.update({f"{lab}_p05": p05, f"{lab}_p50": p50, f"{lab}_p95": p95, f"{lab}_mean": v.mean()})
                    d = out[arm][pr][side][:, j] - out["inforce"][pr][side][:, j]
                    r.update(
                        paired_diff_p50=float(np.median(d)),
                        paired_diff_p05=float(np.percentile(d, 5)),
                        paired_diff_p95=float(np.percentile(d, 95)),
                        paired_diff_mean=float(d.mean()),
                        share_draws_moved=float(np.mean(np.abs(d) > 1e-9)),
                    )
                    rows.append(r)
    sha = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--untracked-files=no"], capture_output=True, text=True).stdout.strip()
    df = pd.DataFrame(rows).assign(seed=a.seed, draws=a.n, git=sha + ("+wt" if dirty else ""), decision="D-RS-WF6-02")
    df.to_csv(ROOT / "validation/restructure/wf6/WF6_WHATIF.csv", index=False, float_format="%.6g")
    print(
        df[["arm", "pair", "q", "side", "old_p50", "new_p50", "paired_diff_p50", "paired_diff_p05", "paired_diff_p95", "paired_diff_mean"]]
        .round(4)
        .to_string(index=False)
    )


if __name__ == "__main__":
    main()
