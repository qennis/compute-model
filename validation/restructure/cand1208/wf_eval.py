"""Waterfall of the re-freeze grid-20261207r-f247787f: one grid-path evaluation inside a code tree exported with git archive (method
D-RS-GRID-41, as validation/restructure/cand1207/tools/waterfall.py eval --path grid and states_eval.py). Runs inside the tree.

usage: wf_eval.py --root TREE --out X.npz --n 2000 --seeds 1 2 3 4 5 [--state NAME=resp1,resp2 ...]
  no --state: the headline only (grid.build.plan's match_s4281 + retal_tc combo, its cfg_model and c_A), key 'headline'.
  --state NAME=r1,r2: the headline policy and retal_tc with responses r1, r2. If the combo is in plan()'s core it is used as built;
    otherwise (a stub entry: combine() runs only example entries) the combo is plan()'s match_s4281 + retal_tc + realloc_none with the
    stub's own model_flags / c_A laid on top (what the stub would be once it is made an example).
Saves per seed, per state, per side: the installed delay at q8, q16, q28 (n x 3), keys '<state>|<side>_s<seed>'."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import numpy as np

QS = (8, 16, 28)
SERIES = {"relative": "relative_installed", "china": "delay_china_installed", "west": "delay_west_installed"}


def main() -> int:
    """Evaluate the headline (or the named states) per seed and save the delays to an .npz."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3, 4, 5])
    ap.add_argument("--state", action="append", default=[])
    a = ap.parse_args()
    root = Path(a.root).resolve()
    sys.path.insert(0, str(root))
    os.chdir(root)
    from model import bseries, core
    from grid import build as gb
    from pipeline.restructure import policy_run as pr
    from library import combo_id, to_model_inputs

    cfg0, table, grid_, lib = gb.setup()
    pr.set_cut_high(table)
    P_ = gb.plan(lib, cfg0)
    by = {x["combo"]: x for x in P_["core"]}
    head = "+".join(gb.HEADLINE)
    states = {"headline": by[head]}
    for s in a.state:
        name, rs = s.split("=", 1)
        rs = [r for r in rs.split(",") if r]
        cid = combo_id(gb.HEADLINE[0], gb.HEADLINE[1], *rs, lib=lib)
        if cid in by:
            states[name] = dict(by[cid], how="plan")
        else:
            base = [r for r in rs if lib.get(r)["status"] == "example"]
            extra = [r for r in rs if lib.get(r)["status"] != "example"]
            bid = combo_id(gb.HEADLINE[0], gb.HEADLINE[1], *base, lib=lib)
            hc = dict(by[bid])
            cm, cA = dict(hc["cfg_model"]), dict(hc["c_A"])
            for r in extra:
                mi = to_model_inputs(lib.get(r))
                for k, v in mi.cfg_model.items():
                    cm[k] = v
                cA.update(mi.c_A)
            states[name] = dict(hc, combo=cid, cfg_model=cm, c_A=cA, how=f"stub overlay on {bid}")
        print(name, states[name]["combo"], states[name].get("how", "plan"), states[name]["cfg_model"], flush=True)
    grid = core.make_grid(cfg0["horizon"])
    res = {}
    for name, hc in states.items():
        pair = (gb._scen(hc), hc["retal"])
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
        for seed in a.seeds:
            P = gb.batch_P(table, c, seed, a.n)
            ser, _ = bseries.series(P, c, grid, [pair])
            s = ser[pair]
            for side, k in SERIES.items():
                res[f"{name}|{side}_s{seed}"] = np.asarray(s[k][:, list(QS)], dtype=float)
            del ser, P
        print(name, "q16 rel p50 (all seeds)", float(np.median(np.concatenate([res[f"{name}|relative_s{s}"][:, 1] for s in a.seeds]))), flush=True)
    np.savez(a.out, **res)
    return 0


if __name__ == "__main__":
    sys.exit(main())
