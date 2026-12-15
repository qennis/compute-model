"""QV: the two robustness specifications on a toy run. Paired draws, toy config, phase-6 block; none / mix / full (M, M-mix, M-full)
against TC; the 16-quarter (and 8-quarter) median and p90 of the headline outcome (relative_installed) and of China's own delay (delay_china_installed),
months, under the default, litho_uptime_floor (model.litho_uptime_floor record) and alt_tier_tsv (model.alt_tier_tsv on), with the
paired change's median and p90 against the default.
Run from the repository root: PYTHONPATH=. nice -n 10 python docs/hillclimb/rederive/QV/toy_effect.py <draws> [seed]"""
import sys

import numpy as np
import yaml

from model import batch, bseries
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args

n = int(sys.argv[1])
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 11
cfg = yaml.safe_load(open("configs/toy.yaml"))
table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
cfg = dict(cfg, phase2=cfg["phase6"])
grid = make_grid(cfg["horizon"])
names, X = sample(table, n, seed, *sampling_args(cfg))
P = batch.values_batch(table, names, X)
pairs = [("M", "TC"), ("M-mix", "TC"), ("M-full", "TC")]
labels = {"M": "none", "M-mix": "mix", "M-full": "full"}
res = {}
for v in ("default", "litho_uptime_floor", "alt_tier_tsv"):
    c = cfg if v == "default" else dict(cfg, model=dict(cfg["model"], **cfg["variants"][v]))
    res[v] = bseries.series(P, c, grid, pairs)[0]
print(f"{n} draws, seed {seed}")
print("quarter | series | spec | priority | median | p90 | paired change: median | p90 | p10")
for q in (16, 8):
    for ser in ("relative_installed", "delay_china_installed"):
        for v in ("default", "litho_uptime_floor", "alt_tier_tsv"):
            for a, b in pairs:
                x = res[v][a, b][ser][:, q]
                d = x - res["default"][a, b][ser][:, q]
                print(f"{q} | {ser} | {v} | {labels[a]} | {np.median(x):.2f} | {np.percentile(x, 90):.2f} | {np.median(d):+.3f} | "
                      f"{np.percentile(d, 90):+.3f} | {np.percentile(d, 10):+.3f}")
