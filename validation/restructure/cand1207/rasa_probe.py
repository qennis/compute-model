"""RASA-wiring probe (a review check of the candidate build). Runs in an exported tree of 534c7328.
Pairs match_s4281+retal_tc (headline) and match_rasa+retal_tc on the same draws (grid.build's setup/plan/batch_P + bseries.series),
under four settings: as built; drawn US rule off (rule_prob 0); drawn rule late (enact_q 12); RASA's reach forced to 0.99 on its own row.
Prints, per setting, the max |diff| over draws and steps and the median at q16 / q28 of delay_china_installed and relative_installed."""

import os
import sys
from pathlib import Path
import numpy as np

root, n, seed = Path(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
sys.path.insert(0, str(root))
os.chdir(root)
from model import bseries, core
from grid import build as gb
from pipeline.restructure import policy_run as pr

cfg0, table, grid_, lib = gb.setup()
gb.WEST_CORE_DEFAULT[0] = cfg0["model"].get("west_core", "buildout") == "stockflow"
pr.set_cut_high(table)
P_ = gb.plan(lib, cfg0)
C = {x["combo"]: x for x in P_["core"] if x["combo"] in ("match_s4281+retal_tc", "match_rasa+retal_tc")}
assert len(C) == 2, C.keys()
for k, x in C.items():
    print(k, "cfg_model", x["cfg_model"], "c_A keys", len(x["c_A"]), "c_A==s4281", x["c_A"] == C["match_s4281+retal_tc"]["c_A"], flush=True)
grid = core.make_grid(cfg0["horizon"])
P0 = gb.batch_P(table, cfg0, seed, n)
for k in (
    "nonfab.rented.rule_prob",
    "nonfab.rented.rule_u",
    "nonfab.rented.rule_enact_q",
    "nonfab.rented.cut_lag_q",
    "nonfab.rented.rule_reach",
    "nonfab.rented.rasa_lag_q",
):
    v = np.asarray(P0[k], dtype=float)
    print(f"  drawn {k}: min {v.min():.3f} med {np.median(v):.3f} max {v.max():.3f}", flush=True)


def run(combo, P, extra_cA=None):
    """China and relative installed delay series of one combo on draws P, with optional extra c_A keys."""
    x = C[combo]
    pair = (gb._scen(x), x["retal"])
    c_A = dict(x["c_A"], **(extra_cA or {}))
    c = dict(
        cfg0,
        model=dict(cfg0["model"], **x["cfg_model"]),
        phase2={
            "headline": pair[0],
            "allied": {pair[0]: c_A},
            "retaliation": {"R0": {}, pair[1]: dict(gb._mi(lib, pair[1]).c_Z)},
            "report": {"grid": [list(pair)]},
        },
    )
    ser, _ = bseries.series(dict(P), c, grid, [pair])
    s = ser[pair]
    return {k: np.asarray(s[k], dtype=float) for k in ("delay_china_installed", "relative_installed")}


settings = {
    "as_built": (lambda P: P, None),
    "drawn_rule_off(rule_prob=0)": (lambda P: dict(P, **{"nonfab.rented.rule_prob": 0.0}), None),
    "drawn_rule_late(enact_q=12)": (lambda P: dict(P, **{"nonfab.rented.rule_enact_q": 12.0}), None),
    # RASA reach on its own row (the measure's reach key repointed for both combos; inert for the headline: no CHIPS_rented there)
    "rasa_reach_0.99_own_row": (lambda P: dict(P, **{"probe.rasa_reach": 0.99}), {"reach:CHIPS_rented": "probe.rasa_reach"}),
}
rows = []
for name, (fP, xc) in settings.items():
    P = fP(P0)
    a = run("match_s4281+retal_tc", P)
    b = run("match_rasa+retal_tc", P, xc)
    for k in a:
        d = np.abs(b[k] - a[k])
        line = (
            name,
            k,
            float(np.nanmax(d)),
            bool(np.array_equal(a[k], b[k])),
            float(np.median(a[k][:, 16])),
            float(np.median(b[k][:, 16])),
            float(np.median(a[k][:, 28])),
            float(np.median(b[k][:, 28])),
        )
        rows.append(line)
        print(
            f"{name:30s} {k:22s} maxabs {line[2]:.4g} identical {line[3]}  q16 med s4281 {line[4]:.4f} rasa {line[5]:.4f}  "
            f"q28 med s4281 {line[6]:.4f} rasa {line[7]:.4f}",
            flush=True,
        )
import csv

with open(Path(sys.argv[4]), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["setting", "series", "max_abs_diff", "bit_identical", "q16_median_s4281", "q16_median_rasa", "q28_median_s4281", "q28_median_rasa"])
    w.writerows(rows)
