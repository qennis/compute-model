"""Block WFI, step 1: the effect of a form-specific reach on tungsten, approximated on main's code by a patch held in memory (no file
changes). The West's direct Chinese tungsten flow (west.tungsten.china_share less the Japanese node's feed, model.subtier_shares net)
is split into a share f arriving as WF6 (not controlled: no live cut, pre_cut 0; a truce collapse reaches it at depth r x d) and 1 - f
in controlled forms (powder, APT, carbide: pre_cut and the depth d as now). The Japanese node's Chinese feed (powder, APT: controlled)
keeps the current netted depth (d - pre_cut) / (1 - pre_cut). In bwest._sites, for the tungsten row only:
    pre_D = (1 - f) x pre_cut                    (the baseline's live cut on the direct flow)
    total_D = f r d + (1 - f) max(d, pre_cut)    (share of the pre-control direct flow withheld under the collapse)
    cz_D = max(0, total_D - pre_D) / (1 - pre_D) (the code's netted depth on what pre_D leaves)
f = 0 is the code as it stands for every r (identity checked below). Paired toy draws, phase-6 block, M, M-mix, M-full against TC.
Run from the repository root: PYTHONPATH=. nice -n 10 python docs/hillclimb/rederive/WFI/form_split_effect.py <draws> [seed]"""
import copy
import sys

import numpy as np
import yaml

import model.bwest as bwest
from model import batch, bseries
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args

OLD = "    live = 1 - pre\n"
NEW = '''    if "wfi.f" in P and "tungsten" in inputs:                        # block WFI's measurement patch (in memory only)
        jt = inputs.index("tungsten")
        f_, r_ = V(P["wfi.f"]), V(P["wfi.r"])
        d_ = M(lambda j: c_Z.get(j, 0.0))[jt] * (1.0 if lever[jt, 0] else 0.0)
        p_ = pre[jt]
        pe = (1 - f_) * p_
        tot = f_ * r_ * d_ + (1 - f_) * np.maximum(d_, p_)
        cz = cz.copy()
        cz[jt] = np.where(d_ != 0, np.maximum(0.0, tot - pe) / np.maximum(1 - pe, 1e-12), 0.0)
        pre = pre.copy()
        pre[jt] = pe
    live = 1 - pre
'''
src = open(bwest.__file__).read()
assert src.count(OLD) == 1
exec(compile(src.replace(OLD, NEW), bwest.__file__, "exec"), bwest.__dict__)

n = int(sys.argv[1])
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 11
cfg = yaml.safe_load(open("configs/toy.yaml"))
assert cfg["model"]["retal_depth"] == "total" and cfg["model"]["node_depth"] == "net" and cfg["model"]["subtier_shares"] == "net"
table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
cfg = dict(cfg, phase2=cfg["phase6"])
grid = make_grid(cfg["horizon"])
names, X = sample(table, n, seed, *sampling_args(cfg))
P = batch.values_batch(table, names, X)
pairs = [("M", "TC"), ("M-mix", "TC"), ("M-full", "TC")]
settings = {"f0 r1 (identity)": (0.0, 1.0), "f0.5 r0": (0.5, 0.0), "f0.5 r1": (0.5, 1.0), "f1 r0": (1.0, 0.0), "f1 r1": (1.0, 1.0)}
res = {"base": bseries.series(dict(P), cfg, grid, pairs)[0]}
for k, (f, r) in settings.items():
    Q = dict(P)
    Q["wfi.f"], Q["wfi.r"] = np.full(n, f), np.full(n, r)
    res[k] = bseries.series(Q, cfg, grid, pairs)[0]
E = P["west.tungsten.china_share"]
k_ = P["node.JP.tungsten.share"] * P["node.JP.tungsten.upstream"]
print(f"{n} draws, seed {seed}; direct share D = max(0, (E - k) / (1 - k)) > 0 in {np.mean(E > k_):.3f} of draws; "
      f"D median {np.median(np.maximum(0, (E - k_) / (1 - k_))):.3f}, p95 {np.percentile(np.maximum(0, (E - k_) / (1 - k_)), 95):.3f}")
for s in ("delay_west_installed", "relative_installed"):
    print(f"\n{s} at 16 quarters (months). base median | setting median | setting - base: p5 | median | mean | p95 | max abs")
    for a, r in pairs:
        x = res["base"][a, r][s][:, 16]
        for k in settings:
            d = res[k][a, r][s][:, 16] - x
            print(f"{a} {k} | {np.median(x):.3f} | {np.median(res[k][a, r][s][:, 16]):.3f} | {np.percentile(d, 5):.3f} | {np.median(d):.3f} | "
                  f"{d.mean():.3f} | {np.percentile(d, 95):.3f} | {np.abs(d).max():.3f}")
