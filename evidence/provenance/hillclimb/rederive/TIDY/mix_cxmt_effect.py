"""Block TIDY item 3 (block SPL section 6, item 2): under the mix channel the AI fabs' "near" tools (their other products) move into the
AI subfleet and count as logic capacity. For the logic chain (litho, etch, track) the AI fabs are SMIC's advanced lines, the
Huawei-linked fabs and CXMT (fleet.logic.ai_fab_share), so CXMT's commodity-DRAM tools are in the near pool. This measures what
routing them nowhere does: the logic chain's near pool scaled by 1 - h, h = fleet.logic.ai_hbm_share (CXMT's share of the AI fabs'
tools, under block SPL's proportionality assumption), against the model as it is (main a180e868, front_end_split split; near_split pooled, the rule before, once the flag exists).
Under the flag, near_split split equals this scaling bit for bit (tests/test_near_split.py), so this is also the flag's effect. The scaling acts on
every use of `near`: the mix channel, the service channel's donors under mix (the rest's servicers sent to the AI subfleet) and the
idle_tools net pool (off by default). So it bounds the mix channel's own share from above. The HBM chain's near pool is CXMT's own
and is left alone. Paired draws, toy config, phase-6 block, M, M-mix and M-full against TC, at 16 and 8 quarters after the cut.
Run from the repository root: PYTHONPATH=. nice -n 10 python docs/hillclimb/rederive/TIDY/mix_cxmt_effect.py <draws> [seed]"""
import sys

import numpy as np
import yaml

from model import batch, bchina, bseries
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args

n = int(sys.argv[1])
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 5
cfg = yaml.safe_load(open("configs/toy.yaml"))
table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
cfg = dict(cfg, phase2=cfg["phase6"], model=dict(cfg["model"], near_split="pooled"))   # the rule before (a no-op before the flag)
grid = make_grid(cfg["horizon"])
names, X = sample(table, n, seed, *sampling_args(cfg))
P = batch.values_batch(table, names, X)
pairs = [("M", "TC"), ("M-mix", "TC"), ("M-full", "TC")]
key = cfg["china"]["hbm_share"]
orig = bchina._fleet_shares


def no_cxmt_near(p, grid, name, chain, cfg_model, N):
    out = orig(p, grid, name, chain, cfg_model, N)
    if chain == "logic":
        h = np.asarray(p[key], dtype=float)
        out = dict(out, near=out["near"] * (1.0 - (h[:, None] if h.ndim == 1 else h)))
    return out


res = {}
for lab in ("as_is", "no_cxmt_near"):
    bchina._fleet_shares = orig if lab == "as_is" else no_cxmt_near
    res[lab] = bseries.series(dict(P), cfg, grid, pairs)[0]
bchina._fleet_shares = orig
print(f"{n} draws, seed {seed}; front_end_split {cfg['model'].get('front_end_split')}, near_split {cfg['model'].get('near_split')}; h = {key}: p5 {np.percentile(P[key], 5):.3f}, "
      f"median {np.median(P[key]):.3f}, p95 {np.percentile(P[key], 95):.3f}")
print("scenario | quarter | China's delay, as is median | no CXMT near median | change: p5 | median | mean | p95 | max | |change| > 0.05 share")
for a, _ in pairs:
    for q in (16, 8):
        x, y = res["as_is"][a, "TC"]["delay_china_installed"][:, q], res["no_cxmt_near"][a, "TC"]["delay_china_installed"][:, q]
        d = y - x
        print(f"{a} | {q} | {np.median(x):.3f} | {np.median(y):.3f} | {np.percentile(d, 5):.3f} | {np.median(d):.3f} | {d.mean():.3f} | "
              f"{np.percentile(d, 95):.3f} | {d.max():.3f} | {(np.abs(d) > 0.05).mean():.3f}")
for a, _ in pairs:
    x, y = res["as_is"][a, "TC"]["relative_installed"][:, 16], res["no_cxmt_near"][a, "TC"]["relative_installed"][:, 16]
    print(f"{a} relative delay at 16 quarters: as is median {np.median(x):.3f}, no CXMT near median {np.median(y):.3f}, "
          f"change median {np.median(y - x):.3f}, p95 {np.percentile(y - x, 95):.3f}")
