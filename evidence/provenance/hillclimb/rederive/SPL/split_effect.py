"""Block SPL, step 1 (on main's code before the flag, ed1b9a28): China's delay with the pooled front end (fleet.logic.ai_hbm_share as
drawn: the share h of the AI subfleet's scanners, CXMT's, fades on the G4 curve and still counts as logic) against the split (h = 0:
the logic chain's scanners on the SMIC N+2 curve alone, CXMT's DRAM share feeding nothing). Paired draws, toy config, phase-6 block
(the lead slice's defaults), M, M-mix and M-full against TC, at 16 and 8 quarters after the cut. Under the flag, front_end_split split
equals pooled at h = 0 bit for bit (tests/test_front_end_split.py), so this is also the flag's effect.
Run from the repository root: PYTHONPATH=. nice -n 10 python docs/hillclimb/rederive/SPL/split_effect.py <draws> [seed]"""
import sys

import numpy as np
import yaml

from model import batch, bseries
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args

n = int(sys.argv[1])
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 11
cfg = yaml.safe_load(open("configs/toy.yaml"))
table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
cfg = dict(cfg, phase2=cfg["phase6"], model=dict(cfg["model"], front_end_split="pooled"))   # the rule before (a no-op before the flag)
grid = make_grid(cfg["horizon"])
names, X = sample(table, n, seed, *sampling_args(cfg))
P = batch.values_batch(table, names, X)
pairs = [("M", "TC"), ("M-mix", "TC"), ("M-full", "TC")]
key = cfg["china"]["hbm_share"]
res = {}
for lab in ("pooled", "split"):
    Q = dict(P)
    if lab == "split":
        Q[key] = np.zeros(n)
    res[lab] = bseries.series(Q, cfg, grid, pairs)[0]
print(f"{n} draws, seed {seed}; h = {key} drawn: p5 {np.percentile(P[key], 5):.3f}, median {np.median(P[key]):.3f}, p95 {np.percentile(P[key], 95):.3f}")
print("scenario | quarter | China's delay, pooled median | split median | split - pooled: p5 | median | mean | p95 | max | share of draws > 0.05 months")
for a, _ in pairs:
    for q in (16, 8):
        x, y = res["pooled"][a, "TC"]["delay_china_installed"][:, q], res["split"][a, "TC"]["delay_china_installed"][:, q]
        d = y - x
        print(f"{a} | {q} | {np.median(x):.3f} | {np.median(y):.3f} | {np.percentile(d, 5):.3f} | {np.median(d):.3f} | {d.mean():.3f} | "
              f"{np.percentile(d, 95):.3f} | {d.max():.3f} | {(d > 0.05).mean():.3f}")
print("scenario | the AI subfleet's scanner fade loss at 16 quarters, pooled median | split median | split - pooled median | p95")
for a, _ in pairs:
    x, y = res["pooled"][a, "TC"]["fade_loss_ai"][:, 16], res["split"][a, "TC"]["fade_loss_ai"][:, 16]
    print(f"{a} | {np.median(x):.3f} | {np.median(y):.3f} | {np.median(y - x):.3f} | {np.percentile(y - x, 95):.3f}")
x, y = res["pooled"]["M", "TC"]["relative_installed"][:, 16], res["split"]["M", "TC"]["relative_installed"][:, 16]
print(f"M relative delay (China less the West) at 16 quarters: pooled median {np.median(x):.3f}, split median {np.median(y):.3f}, "
      f"split - pooled median {np.median(y - x):.3f}, p95 {np.percentile(y - x, 95):.3f}")
