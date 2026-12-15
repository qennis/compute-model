"""Independent re-derivation evaluator. Runs inside an exported tree of 7ef449f1 (build grid-20261207r-f247787f).
grid path: grid.build's own setup/plan/batch_P + bseries.series on the headline combo alone; config path: configs/toy.yaml lead slice, pair M x TC.
Saves the full per-draw (N, K+1) delay series; no quantiles here."""

import os
import sys
from pathlib import Path
import numpy as np

root, path, n, out = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]), sys.argv[4]
seeds = [int(x) for x in sys.argv[5:]]
sys.path.insert(0, str(root))
os.chdir(root)
from model import batch, bseries, core, phase2

KEYS = [f"{s}_{m}" for m in ("installed", "used_trend", "used_flat") for s in ("delay_china", "delay_west", "relative")]
if path == "config":
    import yaml
    from model.p6out import LEAD, slice_cfg

    cfg = yaml.safe_load(open(root / "configs/toy.yaml"))
    cfg["params_dir"] = str(root / cfg["params_dir"])
    c = slice_cfg(dict(cfg, phase2=dict(cfg["phase6"])), *LEAD)
    table = core.apply_overrides(core.load_params(c["params_dir"]), c.get("overrides"))
    pair = ("M", "TC")
    phase2._CUT_HIGH["v"] = core.ranged(table).get("scenario.cut_start_q", (0, 0, float(table.value_central["scenario.cut_start_q"])))[2]

    def draw(seed):
        names, X = core.sample(table, n, seed, *core.sampling_args(c))
        return batch.values_batch(table, names, X)
else:
    from grid import build as gb
    from pipeline.restructure import policy_run as pr

    cfg0, table, grid_, lib = gb.setup()
    gb.WEST_CORE_DEFAULT[0] = cfg0["model"].get("west_core", "buildout") == "stockflow"
    pr.set_cut_high(table)
    P_ = gb.plan(lib, cfg0)
    hc = [x for x in P_["core"] if x["combo"] == "match_s4281+retal_tc"]
    assert len(hc) == 1
    hc = hc[0]
    assert hc["entry"] == "match_s4281" and hc["retal"] == "retal_tc" and not hc["responses"], hc
    pair = (gb._scen(hc), hc["retal"])
    # which group the build ran it in (for the note)
    for gi, g in enumerate(gb.groups(P_)):
        if any(x["combo"] == hc["combo"] for x in g):
            print("build group", gi, "combos", len(g), "pairs[0]", gb._scen(g[0]), g[0]["retal"], "cfg_model", hc["cfg_model"], flush=True)
    c = dict(
        cfg0,
        model=dict(cfg0["model"], **hc["cfg_model"]),
        phase2={
            "headline": pair[0],
            "allied": {pair[0]: hc["c_A"]},
            "retaliation": {"R0": {}, pair[1]: dict(gb._mi(lib, pair[1]).c_Z)},
            "report": {"grid": [list(pair)]},
        },
    )

    def draw(seed):
        return gb.batch_P(table, c, seed, n)


grid = core.make_grid(c["horizon"])
res = {}
for seed in seeds:
    P = draw(seed)
    ser, _ = bseries.series(P, c, grid, [pair])
    s = ser[pair]
    for k in KEYS:
        res[f"{k}|s{seed}"] = np.asarray(s[k], dtype=float)
    print("seed", seed, "done", res[f"relative_installed|s{seed}"].shape, flush=True)
    del ser, P
np.savez(out, **res)
