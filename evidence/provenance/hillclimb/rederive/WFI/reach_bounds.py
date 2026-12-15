"""Block WFI, step 0 (main's code, no change): bounds on what a form-specific reach of the truce-collapse depth on tungsten and InP
could do to the headline. Paired toy draws, phase-6 block (the lead slice's defaults), M, M-mix and M-full against TC.
Settings (each against `base`, the toy as it stands):
  w0      tungsten's TC depth 0: the collapse reaches no tungsten form (direct flow and, through cascade x direct, the nodes' feed);
  w1      tungsten's TC depth 1 and west.tungsten.pre_cut 0: a collapse that names every form, WF6 included, on a flow no live control
          has thinned (WF6 is uncontrolled and rising); the most a form-specific reach could add;
  i0, i1  the same for inp;
  wi0, wi1 both.
Any form-specific reach row lies between the 0 and 1 settings for its input, so if neither moves the 16-quarter delay by more than
0.2 months at the median or 0.5 at p95, the brief's threshold for a code change is not met.
Run from the repository root: PYTHONPATH=. nice -n 10 python docs/hillclimb/rederive/WFI/reach_bounds.py <draws> [seed]"""
import copy
import sys

import numpy as np
import yaml

from model import batch, bseries
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args

n = int(sys.argv[1])
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 11
cfg0 = yaml.safe_load(open("configs/toy.yaml"))
table = apply_overrides(load_params(cfg0["params_dir"]), cfg0.get("overrides"))
cfg0 = dict(cfg0, phase2=cfg0["phase6"])
grid = make_grid(cfg0["horizon"])
names, X = sample(table, n, seed, *sampling_args(cfg0))
P = batch.values_batch(table, names, X)
pairs = [("M", "TC"), ("M-mix", "TC"), ("M-full", "TC")]


def setting(inputs, depth):
    cfg = copy.deepcopy(cfg0)
    Q = dict(P)
    for j in inputs:
        cfg["phase2"]["retaliation"]["TC"][j] = float(depth)
        if depth == 1:
            Q[f"west.{j}.pre_cut"] = np.zeros(n)
    return cfg, Q


runs = {"base": (cfg0, P)}
for lab, inputs in (("w", ["tungsten"]), ("i", ["inp"]), ("wi", ["tungsten", "inp"])):
    for d in (0, 1):
        runs[f"{lab}{d}"] = setting(inputs, d)
res = {k: bseries.series(Q, cfg, grid, pairs)[0] for k, (cfg, Q) in runs.items()}
print(f"{n} draws, seed {seed}; retal.TC.depth p5/median/p95 {np.percentile(P['retal.TC.depth'], [5, 50, 95]).round(3)}; "
      f"west.tungsten.pre_cut median {np.median(P['west.tungsten.pre_cut']):.3f}; west.inp.pre_cut median {np.median(P['west.inp.pre_cut']):.3f}")
for s in ("delay_west_installed", "relative_installed", "delay_china_installed"):
    print(f"\n{s} at 16 quarters (months). base median | setting median | setting - base: p5 | median | mean | p95 | max abs")
    for a, r in pairs:
        x = res["base"][a, r][s][:, 16]
        for k in runs:
            if k == "base":
                continue
            y = res[k][a, r][s][:, 16]
            d = y - x
            print(f"{a} {k} | {np.median(x):.3f} | {np.median(y):.3f} | {np.percentile(d, 5):.3f} | {np.median(d):.3f} | {d.mean():.3f} | "
                  f"{np.percentile(d, 95):.3f} | {np.abs(d).max():.3f}")
