"""Lane FADEREACH effect driver (scratch; run from ~/match_wt/fadereach root). M x TC realloc_none, seed 1 (grid.build's probe seed),
n draws, as the read-only fade diagnostics built the cell (grid.build setup / set_cut_high / plan / batch_P / bseries.series). Each
state: model overrides, china overrides, P pins (a value for every draw), or a table-row change (a new P on the same seed). Writes
the relative series at q8 / q16 / q28 per state to an npz."""
import copy
import json
import os
import sys
import time

os.environ.setdefault("NUMBA_NUM_THREADS", "2")
os.environ.setdefault("MATCH_WORKERS", "2")
sys.path.insert(0, os.getcwd())
import numpy as np  # noqa: E402

from grid import build as gb  # noqa: E402
from model import bchina, bseries  # noqa: E402
from pipeline.restructure import policy_run as pr  # noqa: E402

COMBO = os.environ.get("FR_COMBO", "match_s4281+retal_tc+realloc_none")
spec = json.loads(open(sys.argv[1]).read())
out_path = sys.argv[2]
n = int(sys.argv[3]) if len(sys.argv) > 3 else 1000

cfg0, table, grid, lib = gb.setup()
gb.WEST_CORE_DEFAULT[0] = cfg0["model"].get("west_core", "buildout") == "stockflow"
pr.set_cut_high(table)
P_ = gb.plan(lib, cfg0)
c = next(c for c in P_["core"] if c["combo"] == COMBO)
assert not c["cfg_model"], c["cfg_model"]
scen, ret = gb._scen(c), c["retal"]
retal = {ret: dict(gb._mi(lib, ret).c_Z)}
print("combo", COMBO, "scen", scen, "retal", ret, flush=True)


def cfg_for(allied, model_over, china_over):
    ch = copy.deepcopy(cfg0["china"])
    for k, v in (china_over or {}).items():
        ch[k] = dict(ch.get(k, {}), **v) if isinstance(v, dict) else v
    return dict(cfg0, model=dict(cfg0["model"], **model_over), china=ch,
                phase2={"headline": scen, "allied": allied, "retaliation": {"R0": {}, **retal}, "report": {"grid": [[scen, ret]]}})


# measurement patches (D-RS-FADE-06k, 06m; never in the model): stocked_no_pin = parts_supply stocked with the part-cut effectiveness
# as drawn on its items (the stockpile sub-leg alone); dry_keep_relief = parts_supply dry whose no-leak parts keep the relief factor (bite 1 drops
# leakage AND relief; the reach factor applies to services only, bchina._Cuts.reach_of)
_bite0, _cut = bchina._Cuts.bite0, bchina._Cuts.cut


def bite0_no_pin(self, kind, pinned=False):
    return _bite0(self, kind, False)


def cut_keep_relief(self, lever, item, kind=None):
    kind = kind or item.split(":")[0]
    if kind == "part" and self.cfg["model"].get("parts_supply") == "dry" and item in self.cfg["china"]["parts_supply"]["items"] \
            and not (self.c_A.get(f"off:{item}") or (item.count(":") == 2 and self.c_A.get(f"off:{item.rsplit(':', 1)[0]}"))):
        key = ("cut", lever, item, kind)
        if key not in self._memo:
            self._memo[key] = bchina._nt(self.win(lever) * self.relief_of(kind, lever) * self.partial(self.whole(lever, item), kind),
                                         self.N, self.T)
        return self._memo[key]
    return _cut(self, lever, item, kind)


PATCH = {"stocked_no_pin": ("bite0", bite0_no_pin), "dry_keep_relief": ("cut", cut_keep_relief)}
P0 = gb.batch_P(table, cfg_for({scen: c["c_A"]}, {}, {}), gb.PROBE_SEED, n)
res = {"dt_q": np.array([grid.dt_q])}
for name, v in spec.items():
    t0 = time.time()
    cfg = cfg_for({scen: c["c_A"]}, v.get("model", {}), v.get("china", {}))
    if "table_low" in v:
        t2 = table.copy()
        for k, lo in v["table_low"].items():
            t2.loc[k, "value_low"] = str(lo)
        P = gb.batch_P(t2, cfg, gb.PROBE_SEED, n)
    else:
        P = dict(P0)
    for k, x in v.get("pin", {}).items():
        assert k in P, k
        P[k] = np.full(n, float(table.loc[k, "value_low"]) if x == "low" else float(x))
    bchina._Cuts.bite0 = _bite0
    bchina._Cuts.cut = _cut
    if v.get("patch"):
        setattr(bchina._Cuts, *PATCH[v["patch"]])
    bchina._PCACHE.clear()
    ser, _ = bseries.series(P, cfg, grid, [(scen, ret)])
    s = ser[(scen, ret)][gb.SIDE_SERIES["relative"]]
    for h in (8, 16, 28):
        res[f"{name}|q{h}"] = np.asarray(s[:, h], dtype=float)
    if os.environ.get("FR_ONSET", "1") == "1":    # note 217: the AI subfleet's litho service multiplier (uptime x yield), by step
        bchina._PCACHE.clear()
        b0 = bchina.simulate(dict(P), cfg, grid)
        o = bchina.simulate(dict(P), cfg, grid, c["c_A"], base=b0)
        f = o.get("fade")
        if isinstance(f, dict) and "ai" in f:
            res[f"{name}|fade_ai"] = np.asarray(f["ai"], dtype=float) * np.ones((n, 1))
    print(f"{name}: {time.time() - t0:.1f}s p50 q16 {np.median(res[name + '|q16']):.4f} q28 {np.median(res[name + '|q28']):.4f}", flush=True)
    np.savez(out_path, **res)
