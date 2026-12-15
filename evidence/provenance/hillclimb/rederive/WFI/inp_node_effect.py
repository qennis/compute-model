"""Block WFI, step 2: the reach of the truce-collapse depth to the Japanese InP node's Chinese feed (indium metal, which Ann. 10 does
not list; Ann. 10 lists InP, trimethyl- and triethylindium), approximated on main's code by a patch held in memory. Under
model.node_depth net the node's cascade reads the depth netted by west.inp.pre_cut (the live cut on Chinese InP substrates):
(d - pre) / (1 - pre). Settings for the inp row only: n0, the collapse does not reach indium metal (node cut 0); nd, it does, at the
stated depth d (indium metal has no live control to net). Also for tungsten (tn0, tnd) as a check of the node's form (APT, oxide,
carbide and powder are listed, so the netted depth stands). Paired toy draws, phase-6 block, M, M-mix, M-full against TC.
Run from the repository root: PYTHONPATH=. nice -n 10 python docs/hillclimb/rederive/WFI/inp_node_effect.py <draws> [seed]"""
import sys

import numpy as np
import yaml

import model.bwest as bwest
from model import batch, bseries
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args

OLD = "    live = 1 - pre\n"
NEW = '''    if "wfi.node" in P:                                              # block WFI's measurement patch (in memory only)
        jn = inputs.index(P["wfi.node"][0])
        cz_node = cz_node.copy()
        cz_node[jn] = 0.0 if P["wfi.node"][1] == "0" else M(lambda j: c_Z.get(j, 0.0))[jn]
    live = 1 - pre
'''
src = open(bwest.__file__).read()
assert src.count(OLD) == 1
exec(compile(src.replace(OLD, NEW), bwest.__file__, "exec"), bwest.__dict__)
n = int(sys.argv[1])
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 11
cfg = yaml.safe_load(open("configs/toy.yaml"))
table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
cfg = dict(cfg, phase2=cfg["phase6"])
grid = make_grid(cfg["horizon"])
names, X = sample(table, n, seed, *sampling_args(cfg))
P = batch.values_batch(table, names, X)
pairs = [("M", "TC"), ("M-mix", "TC"), ("M-full", "TC")]
settings = {"inp n0": ("inp", "0"), "inp nd": ("inp", "d"), "tungsten n0": ("tungsten", "0"), "tungsten nd": ("tungsten", "d")}
res = {"base": bseries.series(dict(P), cfg, grid, pairs)[0]}
for k, v in settings.items():
    res[k] = bseries.series(dict(P, **{"wfi.node": v}), cfg, grid, pairs)[0]
print(f"{n} draws, seed {seed}")
for s in ("delay_west_installed", "relative_installed"):
    print(f"\n{s} at 16 quarters (months). base median | setting median | setting - base: p5 | median | mean | p95 | max abs")
    for a, r in pairs:
        x = res["base"][a, r][s][:, 16]
        for k in settings:
            d = res[k][a, r][s][:, 16] - x
            print(f"{a} {k} | {np.median(x):.3f} | {np.median(res[k][a, r][s][:, 16]):.3f} | {np.percentile(d, 5):.3f} | {np.median(d):.3f} | "
                  f"{d.mean():.3f} | {np.percentile(d, 95):.3f} | {np.abs(d).max():.3f}")
