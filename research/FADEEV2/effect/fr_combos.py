"""Lane FADEREACH, D-RS-FADE-06f: model.cut_clock lever vs scenario on every example policy's core combos (plain and with its
trigger retaliation), seed 1. Step 1 (probe, n=100): a combo is 'lagged' when the clock moves any draw at any step of the
relative series (continuous). Step 2: lagged combos at n draws, continuous and reach headline, scenario vs lever, q8/q16/q28.
Run from ~/match_wt/fadereach. Usage: fr_combos.py out.npz n"""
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

out_path, n = sys.argv[1], int(sys.argv[2])
cfg0, table, grid, lib = gb.setup()
gb.WEST_CORE_DEFAULT[0] = cfg0["model"].get("west_core", "buildout") == "stockflow"
pr.set_cut_high(table)
P_ = gb.plan(lib, cfg0)
combos = [c for c in P_["core"] if not c["responses"] or c["combo"] == "match_s4281+retal_tc+realloc_none"]
print(len(combos), "combos", flush=True)


def run(c, model_over, nd, P=None):
    scen, ret = gb._scen(c), c["retal"]
    retal = {ret: dict(gb._mi(lib, ret).c_Z)} if ret != "R0" else {}
    cfg = dict(cfg0, model=dict(cfg0["model"], **c["cfg_model"], **model_over),
               phase2={"headline": scen, "allied": {scen: c["c_A"]}, "retaliation": {"R0": {}, **retal}, "report": {"grid": [[scen, ret]]}})
    if P is None:
        P = gb.batch_P(table, cfg, gb.PROBE_SEED, nd)
    bchina._PCACHE.clear()
    ser, _ = bseries.series(dict(P), cfg, grid, [(scen, ret)])
    return np.asarray(ser[(scen, ret)][gb.SIDE_SERIES["relative"]], dtype=float), P


res, lagged = {}, []
for c in combos:
    t0 = time.time()
    try:
        a, P = run(c, {}, 100)
        b, _ = run(c, {"cut_clock": "lever"}, 100, P)
    except Exception as e:  # noqa: BLE001
        print("ERROR", c["combo"], repr(e)[:200], flush=True)
        continue
    d = np.nanmax(np.abs(b - a))
    print(f"probe {c['combo']}: max |diff| {d:.3g} ({time.time() - t0:.1f}s)", flush=True)
    if d > 0:
        lagged.append(c)
for c in lagged:
    P = None
    for tag, m in (("cont", {}), ("cont_lever", {"cut_clock": "lever"}), ("head", {"fade_form": "reach"}),
                   ("head_lever", {"fade_form": "reach", "cut_clock": "lever"})):
        s, P = run(c, m, n, P)
        for h in (8, 16, 28):
            res[f"{c['combo']}|{tag}|q{h}"] = s[:, h]
    print("done", c["combo"], flush=True)
    np.savez(out_path, **res)
np.savez(out_path, **res)
print("lagged:", [c["combo"] for c in lagged], flush=True)
