"""Block MEMT, step 1: China's delay with the constant value of a capacity-tier chip in inference (mem.alt_inference_value, at the
range 0.3 | 0.6 | 1 block RTL proposed) against the share-dependent value (block RTL's finding M3): in inference a capacity-tier chip
is worth min(1, p/f) + max(0, 1 - p/f) x r of an HBM chip, f the capacity tier's share of the quarter's chips, p the prefill share
(mem.alt_prefill_share), r the decode value (mem.alt_decode_value); the better tier and the training share as before. Paired draws,
toy config, phase-6 block, M, M-mix and M-full against TC, at 16 and 8 quarters. Measured first with a probe in bchina's numpy step
(fleet_probe.diff, on main dd373448; MATCH_NUMBA=0); the flag model.mem_value share is that probe's flow basis bit for bit.
Run from the repository root: PYTHONPATH=. nice -n 10 python docs/hillclimb/rederive/MEMT/share_effect.py <draws> [seed] [flow|fleet]
flow (the flag): f is the capacity tier's share of the quarter's chips; fleet (probe only, with fleet_probe.diff applied and
MATCH_NUMBA=0): of the installed stock (retired at conv.rho; the starting stock all HBM-class)."""
import sys

import numpy as np
import yaml

from model import batch, bseries
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args

n = int(sys.argv[1])
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 11
cfg = yaml.safe_load(open("configs/toy.yaml"))
table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
table.loc["mem.alt_inference_value", "value_high"] = "1"          # block RTL's widening (0.85 -> 1)
cfg = dict(cfg, phase2=cfg["phase6"])
grid = make_grid(cfg["horizon"])
names, X = sample(table, n, seed, *sampling_args(cfg))
P = batch.values_batch(table, names, X)
pairs = [("M", "TC"), ("M-mix", "TC"), ("M-full", "TC")]
res = {}
basis = sys.argv[3] if len(sys.argv) > 3 else "flow"
for lab in ("constant", "share"):
    c = dict(cfg, model=dict(cfg["model"], mem_value=lab, mem_share_basis=basis))
    res[lab] = bseries.series(P, c, grid, pairs)[0]
print(f"{n} draws, seed {seed}, share basis {basis}; alt_inference_value drawn median {np.median(P['mem.alt_inference_value']):.3f}")
print("scenario | quarter | delay constant median | share median | share - constant: p5 | median | mean | p95 | max | share of |d| > 0.05")
for a, _ in pairs:
    for q in (16, 8):
        x, y = res["constant"][a, "TC"]["delay_china_installed"][:, q], res["share"][a, "TC"]["delay_china_installed"][:, q]
        d = y - x
        print(f"{a} | {q} | {np.median(x):.3f} | {np.median(y):.3f} | {np.percentile(d, 5):.3f} | {np.median(d):.3f} | {d.mean():.3f} | "
              f"{np.percentile(d, 95):.3f} | {d.max():.3f} | {(abs(d) > 0.05).mean():.3f}")
for lab in ("constant", "share"):
    for a in ("M", "M-full"):
        x = res[lab][a, "TC"]["delay_china_installed"][:, 16]
        print(f"{lab} {a} q16 delay: p5 {np.percentile(x, 5):.3f} median {np.median(x):.3f} p95 {np.percentile(x, 95):.3f}")
