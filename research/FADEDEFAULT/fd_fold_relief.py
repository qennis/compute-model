"""Lane FADEDEFAULT, D-RS-FADE-07i item 1: paired effect of FB-FD-01's fix (legal x relief_of) vs the pre-fix legal, seed 1 x n (writes validation/restructure/fadedefault/FOLD_ALLIES_RELIEF.csv),
on the M x TC headline and the fold-allies combos. Run from the worktree root."""
import csv, os, sys, time
os.environ.setdefault("NUMBA_NUM_THREADS", "2"); os.environ.setdefault("MATCH_WORKERS", "2")
sys.path.insert(0, os.getcwd())
import numpy as np
from grid import build as gb
from model import bchina, bseries
from pipeline.restructure import policy_run as pr

n = int(sys.argv[2]); out = sys.argv[1]
COMBOS = ["match_s4281+retal_tc+realloc_none", "match_fold_allies+retal_tcf", "match_fold_nlsolo+retal_tcf", "match_nlsolo+retal_tc",
          "match_jpsolo+retal_tc", "match_nlsolo_reimp+retal_tc", "match_jpsolo_reimp+retal_tc"]
cfg0, table, grid, lib = gb.setup()
gb.WEST_CORE_DEFAULT[0] = cfg0["model"].get("west_core", "buildout") == "stockflow"
pr.set_cut_high(table)
P_ = gb.plan(lib, cfg0)
new_legal = bchina._Cuts.legal

def old_legal(self, lever, item):
    c_A = self.c_A
    if c_A.get(f"off:{item}") or (item.count(":") == 2 and c_A.get(f"off:{item.rsplit(':', 1)[0]}")):
        return np.zeros((self.N, self.T))
    return bchina._nt(self.win(lever) * self.partial(self.whole(lever, item), "part"), self.N, self.T)

rows = []
for name in COMBOS:
    c = next(c for c in P_["core"] if c["combo"] == name)
    assert not c["cfg_model"], c["cfg_model"]
    scen, ret = gb._scen(c), c["retal"]
    cfg = dict(cfg0, phase2={"headline": scen, "allied": {scen: c["c_A"]}, "retaliation": {"R0": {}, ret: dict(gb._mi(lib, ret).c_Z)},
                             "report": {"grid": [[scen, ret]]}})
    P = gb.batch_P(table, cfg, gb.PROBE_SEED, n)
    s = {}
    for tag, fn in (("prefix", old_legal), ("fixed", new_legal)):
        t0 = time.time()
        bchina._Cuts.legal = fn
        bchina._PCACHE.clear()
        ser, _ = bseries.series(dict(P), cfg, grid, [(scen, ret)])
        s[tag] = np.asarray(ser[(scen, ret)][gb.SIDE_SERIES["relative"]], dtype=float)
        print(name, tag, f"{time.time() - t0:.1f}s", flush=True)
    bchina._Cuts.legal = new_legal
    for h in (8, 16, 28):
        a, b = s["prefix"][:, h], s["fixed"][:, h]
        d = b - a
        q = lambda x: [float(np.quantile(x, z)) for z in (0.05, 0.5, 0.95)]
        rows.append(dict(combo=name, ease_keys=any(k.startswith("ease_") for k in c["c_A"]), horizon_q=h, n=n,
                         **{f"pre-fix level p{z}": v for z, v in zip(("05", "50", "95"), q(a))},
                         **{f"fixed level p{z}": v for z, v in zip(("05", "50", "95"), q(b))},
                         **{f"paired Δ p{z}": v for z, v in zip(("05", "50", "95"), q(d))},
                         **{"shift in medians": float(np.median(b) - np.median(a)), "draws moved": int(np.sum(d != 0)),
                            "max |Δ|": float(np.max(np.abs(d))), "bit-identical": bool(np.array_equal(a, b))}))
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(rows)
print("ALLDONE", flush=True)
